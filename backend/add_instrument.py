"""Explicitly approved, single-submission transformations of local references."""
from concurrent.futures import ThreadPoolExecutor
import json
from threading import Lock
import uuid
import wave

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.layers import digest, write_json
from backend.storage import DATA_DIR, ROOT
from experiments.add_instrument_pilot import AudioPilot
from experiments.test_generation import now, read_api_key, validate_key

STORE = DATA_DIR/'add_instrument'
LOCK = Lock()
POOL = ThreadPoolExecutor(max_workers=1, thread_name_prefix='add-instrument')
ACTIVE = set()


class Request(BaseModel):
    id: uuid.UUID
    source_id: str = Field(min_length=1, max_length=120)
    instruments: list[str] = Field(min_length=1, max_length=8)
    role: str = Field(default='', max_length=300)
    approve_upload_and_cost: bool


def transform(source, folder, job):
    key = read_api_key()
    if not validate_key(key):
        raise ValueError('Stability API credentials are unavailable locally.')
    if digest(source) != job['source_sha256']:
        raise ValueError('The source changed before submission.')
    report = dict(created_at=now(), max_calls=1, source_sha256=job['source_sha256'],
                  sounds={'mix': dict(parameters=job['settings'], status='not_submitted',events=[],
                                      target_path=str(folder/'preview.wav'), parent_sound_ids=[job['source_id']])})
    experiment = AudioPilot(key,folder/'provider.json',report,source=source,timeout=150)
    try:
        experiment.run_sound('mix')
    finally:
        experiment.session.close()
    item = report['sounds']['mix']
    return dict(audio_sha256=item['sha256'],duration=float(item['audio_metadata']['format']['duration']),
                provider_seconds=item['attempts'][-1]['elapsed_seconds'],
                timings={field:item[field] for field in ('provider_wait_observed_seconds','download_seconds',
                                                        'wav_write_validation_seconds') if field in item})


def router(row, public, register, metadata):
    api = APIRouter(prefix='/api/add-instrument')

    def load(id):
        folder = STORE/id.hex
        path = folder/'job.json'
        if not path.is_file():
            raise HTTPException(404,'Unknown instrument request.')
        job = json.loads(path.read_text())
        if job['status'] in ('queued','running') and id not in ACTIVE:
            job.update(status='interrupted', detail='The server stopped during this request. Check its retained status before starting another.')
        return folder, job

    def response(job):
        result = dict(job)
        if job['status'] in ('ready','saved'):
            result['audio_url'] = f'/api/add-instrument/{job["id"]}/audio'
            result['source_url'] = f'/api/sounds/{job["source_id"]}/audio'
        return result

    @api.get('')
    def requests():
        with LOCK:
            results = []
            for path in sorted(STORE.glob('*/job.json'),key=lambda path:path.stat().st_mtime,reverse=True)[:30]:
                try:
                    _, job = load(uuid.UUID(path.parent.name))
                except ValueError:
                    continue
                results.append(response(job))
            return results

    @api.post('',status_code=202)
    def submit(request: Request):
        if not request.approve_upload_and_cost:
            raise HTTPException(422,'Approve one audio upload and up to eight credits first.')
        names = list(dict.fromkeys(' '.join(name.lower().split()) for name in request.instruments))
        if not all(0<len(name)<=60 for name in names):
            raise HTTPException(422,'Use a name of up to 60 characters for each instrument.')
        role = request.role.strip()
        with LOCK:
            folder = STORE/request.id.hex
            if folder.exists():
                _, job = load(request.id)
                if (job['source_id'],job['instruments'],job['role']) != (request.source_id,names,role):
                    raise HTTPException(409,'This request ID already belongs to a different submission.')
                return response(job)
            if ACTIVE:
                raise HTTPException(409,'Finish the current generation before submitting another.')
            item = row(request.source_id)
            if item.get('simulated') or (item.get('lineage') or {}).get('simulated'):
                raise HTTPException(422,'Choose a real soundtrack to transform.')
            source = ROOT/item['path']
            duration = round(metadata(request.source_id)[0])
            if not 12<=duration<=60:
                raise HTTPException(422,'Choose a soundtrack between 12 and 60 seconds.')
            prompt = ('Add ' + ', '.join(names) + ' to this soundtrack. Follow its timing, key and arrangement. '
                      'Keep the existing instruments and leave room for the new contribution.')
            if role:
                prompt += ' Musical direction: '+role
            job = dict(id=str(request.id), source_id=request.source_id, source_title=item['title'],
                       instruments=names, role=role,
                       source_sha256=digest(source), created_at=now(), kind='transformed_mix',
                       status='queued', target_duration=duration, layer_eligible=False, max_credits=8,
                       settings=dict(model='stable-audio-3', output_format='wav', prompt=prompt,
                                     duration=duration, strength=.35))
            if source.stat().st_size > 90_000_000:
                raise HTTPException(422,'The selected soundtrack is too large to upload.')
            folder.mkdir(parents=True)
            path = folder/'job.json'
            write_json(path,job)
            ACTIVE.add(request.id)

            def work():
                try:
                    with LOCK:
                        job['status']='running'
                        write_json(path,job)
                    result = transform(source,folder,job)
                    if digest(source) != job['source_sha256']:
                        raise ValueError('Source checksum changed.')
                    with wave.open(str(folder/'preview.wav'),'rb') as audio:
                        if audio.getsampwidth() != 2 or not audio.getnframes():
                            raise ValueError('The preview uses an unsupported WAV encoding.')
                    job.update(status='ready',**result)
                except Exception:
                    report_path = folder/'provider.json'
                    detail = 'Generation could not be confirmed. Check provider history before approving a new request.'
                    if report_path.is_file():
                        try:
                            item = json.loads(report_path.read_text())['sounds']['mix']
                            if item.get('generation_id'):
                                detail = 'Stability accepted the request, but no validated preview is ready. The provider result ID is saved locally.'
                        except (KeyError, OSError, ValueError):
                            pass
                    job.update(status='failed',detail=detail)
                finally:
                    with LOCK:
                        try:
                            write_json(path,job)
                        finally:
                            ACTIVE.discard(request.id)

            POOL.submit(work)
            return response(job)

    @api.get('/{id}')
    def status(id: uuid.UUID):
        with LOCK:
            return response(load(id)[1])

    @api.get('/{id}/audio')
    def audio(id: uuid.UUID):
        with LOCK:
            folder, job = load(id)
            if job['status'] not in ('ready','saved'):
                raise HTTPException(404,'Preview unavailable.')
            return FileResponse(folder/'preview.wav', media_type='audio/wav')

    @api.delete('/{id}')
    def discard(id: uuid.UUID):
        with LOCK:
            folder, job = load(id)
            if job['status'] != 'ready':
                raise HTTPException(409,'Only an unsaved preview can be discarded.')
            job['status']='discarded'
            write_json(folder/'job.json',job)
            return response(job)

    @api.post('/{id}/save')
    def save(id: uuid.UUID):
        with LOCK:
            folder, job = load(id)
            if job['status'] not in ('ready','saved'):
                raise HTTPException(409,'A validated preview is required.')
            source = row(job['source_id'])
            if digest(ROOT/source['path']) != job['source_sha256']:
                raise HTTPException(409,'The source changed after generation.')
            path = folder/'preview.wav'
            if not path.is_file() or digest(path) != job['audio_sha256']:
                raise HTTPException(409,'The generated WAV no longer matches the validated preview.')
            item = dict(id='transformed_'+id.hex,title=source['title']+' · '+', '.join(job['instruments']),
                        description='Stable Audio transformation of '+source['title'],
                        tags='Transformed full mix',provenance='Stable Audio · Transformed full mix',
                        path=str(path.relative_to(ROOT)),prompt=job['settings']['prompt'],
                        target_duration_seconds=job['target_duration'],
                        lineage=dict(operation='audio-conditioned transformation', parent_sound_ids=[source['id']],
                                     source_sha256=job['source_sha256'],audio_sha256=job['audio_sha256'],
                                     settings=job['settings'],target_duration_seconds=job['target_duration'],
                                     request_id=job['id']))
            register(item)
            job['status']='saved'
            write_json(folder/'job.json',job)
            return public(item)

    return api
