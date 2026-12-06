"""Explicitly approved instrument requests and local accompaniment auditions."""
from concurrent.futures import ThreadPoolExecutor
import json
import math
import subprocess
import tempfile
from pathlib import Path
from typing import Literal
from threading import Lock
import uuid
import wave

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask

from backend.layers import MODEL_LOCK, digest, write_json
import backend.layers as layer_storage
from backend.layer_review import asset, measure, publish
from backend.voice import base_layer
from backend.storage import DATA_DIR, ROOT
from backend.instrument_conditioning import source_guidance, instructions, isolate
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
    mode: Literal['source_conditioned'] = 'source_conditioned'


class Acceptance(BaseModel):
    confirmed: bool
    offset: float = Field(default=0,ge=-2,le=2)
    allow_partial: bool = False


class AuditionRender(BaseModel):
    offset: float = Field(default=0, ge=-2, le=2)
    source_level: float = Field(ge=0, le=1.5)
    candidate_level: float = Field(ge=0, le=1.5)


def transform(source, folder, job):
    key = read_api_key()
    if not validate_key(key):
        raise ValueError('Stability API credentials are unavailable locally.')
    if digest(source) != job['source_sha256']:
        raise ValueError('The source changed before submission.')
    guidance = source_guidance(source, job.get('voice_source', False))
    job['source_guidance'] = guidance
    job['settings']['prompt'] += ' ' + instructions(guidance, job.get('voice_source', False))
    job.update(provider_mode='audio-to-audio',source_audio_uploaded=False)
    write_json(folder/'job.json', job)
    report = dict(created_at=now(), max_calls=1, source_sha256=job['source_sha256'],
                  source_id=job['source_id'], source_asset=str(source.relative_to(ROOT)),
                  provider_mode='audio-to-audio',source_audio_uploaded=False,
                  sounds={'mix': dict(parameters=job['settings'], status='not_submitted',events=[],
                                      target_path=str(folder/'preview.wav'), parent_sound_ids=[job['source_id']])})
    experiment = AudioPilot(key,folder/'provider.json',report,source=source,source_filename=job.get('upload_filename'),
                            source_mime=job.get('upload_mime','audio/wav'),timeout=150)
    try:
        experiment.run_sound('mix')
    finally:
        experiment.session.close()
        item = report['sounds']['mix']
        job.update(provider_request_id=item.get('generation_id'), provider_status=item.get('status'),
                   source_audio_uploaded=True if item.get('generation_id') else None)
        report.update(source_audio_uploaded=job['source_audio_uploaded'],provider_request_id=job['provider_request_id'])
        experiment.save()
        write_json(folder/'job.json', job)
    item = report['sounds']['mix']
    return dict(audio_sha256=item['sha256'],duration=float(item['audio_metadata']['format']['duration']),
                provider_seconds=item['attempts'][-1]['elapsed_seconds'],
                timings={field:item[field] for field in ('provider_wait_observed_seconds','download_seconds',
                                                        'wav_write_validation_seconds') if field in item})


def router(row, public, register, metadata, service):
    api = APIRouter(prefix='/api/add-instrument')

    def load(id):
        folder = STORE/id.hex
        path = folder/'job.json'
        if not path.is_file():
            raise HTTPException(404,'Unknown instrument request.')
        job = json.loads(path.read_text())
        receipt = folder/'provider.json'
        if receipt.is_file() and job.get('provider_mode')=='audio-to-audio':
            try:
                provider = json.loads(receipt.read_text())['sounds']['mix']
                job.update(provider_request_id=provider.get('generation_id'),provider_status=provider.get('status'))
                if provider.get('generation_id'):
                    job['source_audio_uploaded']=True
            except (OSError,ValueError,KeyError):
                pass
        if job['status'] in ('queued','running') and id not in ACTIVE:
            job.update(status='interrupted', detail='The server stopped during this request. Check its retained status before starting another.')
        return folder, job

    def response(job):
        result = dict(job)
        if job['kind']=='independent_candidate':
            result.update(provider_mode='text-to-audio',source_audio_uploaded=False)
        if job['status'] in ('ready','saved'):
            result['audio_url'] = f'/api/add-instrument/{job["id"]}/audio'
            result['source_url'] = f'/api/sounds/{job["source_id"]}/audio'
            if job['kind']=='source_conditioned':
                result['transformed_url'] = f'/api/add-instrument/{job["id"]}/transformed'
                result['candidate_url'] = (f'/api/add-instrument/{job["id"]}/candidate'
                                           if job.get('isolation',{}).get('candidate_sha256') else None)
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
            raise HTTPException(422,'Approve one instrument generation and up to eight credits first.')
        names = list(dict.fromkeys(' '.join(name.lower().split()) for name in request.instruments))
        if not all(0<len(name)<=60 for name in names):
            raise HTTPException(422,'Use a name of up to 60 characters for each instrument.')
        role = request.role.strip()
        with LOCK:
            folder = STORE/request.id.hex
            if folder.exists():
                _, job = load(request.id)
                if (job['source_id'],job['instruments'],job['role'],job['kind']) != (request.source_id,names,role,request.mode):
                    raise HTTPException(409,'This request ID already belongs to a different submission.')
                return response(job)
            if ACTIVE:
                raise HTTPException(409,'Finish the current generation before submitting another.')
            item = row(request.source_id)
            if item.get('simulated') or (item.get('lineage') or {}).get('simulated'):
                raise HTTPException(422,'Choose a real recording or soundtrack.')
            playback = ROOT/item['path']
            lineage = item.get('lineage') or {}
            source = ROOT/(lineage.get('original_asset') or item['path'])
            if lineage.get('original_asset') and digest(source)!=lineage.get('source_sha256'):
                raise HTTPException(409,'The original uploaded recording changed.')
            try:
                probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries',
                    'format=format_name','-of','json',str(source)],timeout=10))
                format_name=probe['format']['format_name']
            except (OSError,ValueError,KeyError,subprocess.SubprocessError):
                raise HTTPException(422,'The exact original audio could not be validated.') from None
            if format_name not in ('wav','mp3'):
                raise HTTPException(422,'Stability accepts WAV or MP3 originals. This recording is retained, but will not be silently converted or uploaded.')
            actual_duration = metadata(request.source_id)[0]
            if not 6 <= actual_duration <= 380:
                raise HTTPException(422,'Choose an original recording between 6 and 380 seconds; it will be uploaded unchanged.')
            if source.stat().st_size > 99_000_000:
                raise HTTPException(422,'The original audio exceeds the provider upload limit.')
            duration=round(actual_duration,3)
            prompt = ('Use the uploaded audio as the base of the finished track. Preserve its existing voice, '
                      'instruments, rhythm, melody and recognizable phrases. Add a clearly audible new '
                      + ', '.join(names) + ' part to that original audio. Return a complete mix containing '
                      'both the original audio and the new instrument, with the new part present from near '
                      'the beginning through most of the track. Do not simply copy, remaster, or restyle '
                      'the original without adding the requested instrument.')
            if (item.get('lineage') or {}).get('operation')=='recording':
                prompt += ' Keep the original voice audible and add the instrument around its timing and melody.'
            if role:
                prompt += ' Musical direction: '+role
            job = dict(id=str(request.id), source_id=request.source_id, source_title=item['title'],
                       instruments=names, role=role,
                       source_sha256=digest(source),source_asset=str(source.relative_to(ROOT)),
                       playback_sha256=digest(playback),upload_filename='source.'+format_name,
                       upload_mime='audio/wav' if format_name=='wav' else 'audio/mpeg', created_at=now(), kind=request.mode, voice_source=(item.get('lineage') or {}).get('operation')=='recording',
                       status='queued', target_duration=duration, layer_eligible=False, max_credits=8,
                       provider_mode='audio-to-audio',source_audio_uploaded=False,output_kind='transformed_mix',
                       settings=dict(model='stable-audio-3', output_format='wav', prompt=prompt,
                                     duration=math.ceil(duration), strength=.6))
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
                    if digest(source) != job['source_sha256'] or digest(playback)!=job['playback_sha256']:
                        raise ValueError('Source checksum changed.')
                    with wave.open(str(folder/'preview.wav'),'rb') as audio:
                        if audio.getsampwidth() != 2 or not audio.getnframes():
                            raise ValueError('The preview uses an unsupported WAV encoding.')
                    job.update(**result)
                    job['isolation'] = isolate(playback,folder,job,service)
                    job['candidate_check'] = job['isolation'].get('check',{})
                    job['detail'] = job['isolation']['detail']
                    if job['isolation']['status']=='needs_listening':
                        job.update(output_kind='instrument_candidate',candidate_sha256=job['isolation']['candidate_sha256'])
                    job.update(status='ready')
                except Exception:
                    report_path = folder/'provider.json'
                    detail = 'Generation could not be confirmed. Check provider history before approving a new request.'
                    if report_path.is_file():
                        try:
                            item = json.loads(report_path.read_text())['sounds']['mix']
                            job.update(provider_request_id=item.get('generation_id'),provider_status=item.get('status'))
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
            path=candidate_path(folder,job)
            if not path.is_file() or digest(path)!=job.get('candidate_sha256',job['audio_sha256']):
                raise HTTPException(409,'The preview no longer matches its receipt.')
            return FileResponse(path, media_type='audio/wav')

    def candidate_path(folder,job):
        return folder/('candidate.wav' if job.get('output_kind')=='instrument_candidate' else 'preview.wav')

    @api.get('/{id}/transformed')
    def transformed(id: uuid.UUID):
        with LOCK:
            folder,job=load(id)
            path=folder/'preview.wav'
            if job['kind']!='source_conditioned' or not path.is_file() or digest(path)!=job.get('audio_sha256'):
                raise HTTPException(404,'Validated transformed mix unavailable.')
            return FileResponse(path,media_type='audio/wav')

    @api.get('/{id}/candidate')
    def candidate_audio(id: uuid.UUID):
        with LOCK:
            folder,job=load(id)
            path=folder/'candidate.wav'
            if not path.is_file() or digest(path)!=job.get('isolation',{}).get('candidate_sha256'):
                raise HTTPException(404,'Extracted candidate unavailable.')
            return FileResponse(path,media_type='audio/wav')

    def audition_paths(id):
        with LOCK:
            folder, job = load(id)
            if (job['kind'] not in ('independent_candidate','source_conditioned') or job['status'] not in ('ready', 'saved')
                or (job['kind']=='source_conditioned' and job.get('output_kind')!='instrument_candidate')):
                raise HTTPException(409,'A validated instrument candidate is required.')
            source, candidate = service.source(job['source_id']), candidate_path(folder,job)
            if job.get('source_asset') and digest(ROOT/job['source_asset'])!=job['source_sha256']:
                raise HTTPException(409,'The original upload changed.')
            if (not source.is_file() or not candidate.is_file()
                or digest(source)!=job.get('playback_sha256',job['source_sha256']) or digest(candidate)!=job.get('candidate_sha256',job['audio_sha256'])):
                raise HTTPException(409,'The source or candidate audio changed.')
            return dict(audition=True,source=str(source),candidate=str(candidate))

    @api.get('/{id}/alignment')
    def alignment(id: uuid.UUID):
        return measure(audition_paths(id))

    @api.post('/{id}/render-audition')
    def render_audition(id: uuid.UUID, request: AuditionRender):
        paths=audition_paths(id)
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temporary:
            output=Path(temporary.name)
        try:
            measure(dict(**paths,**request.model_dump(),render=str(output)))
        except Exception:
            output.unlink(missing_ok=True)
            raise
        return FileResponse(output,media_type='audio/wav',
                            background=BackgroundTask(output.unlink,missing_ok=True))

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
            if job['kind'] not in ('transformed_mix','source_conditioned'):
                raise HTTPException(409,'Use the instrument-layer review for this candidate.')
            source = row(job['source_id'])
            if digest(ROOT/job.get('source_asset',source['path'])) != job['source_sha256']:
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

    @api.post('/{id}/accept')
    def accept(id: uuid.UUID, request: Acceptance):
        if not request.confirmed:
            raise HTTPException(422,'Listen to both tracks and confirm the candidate is usable.')
        with LOCK:
            folder,job=load(id)
            if (job['kind'] not in ('independent_candidate','source_conditioned') or job['status']!='ready'
                or (job['kind']=='source_conditioned' and job.get('output_kind')!='instrument_candidate')):
                raise HTTPException(409,'A ready independent candidate is required.')
            if (job.get('candidate_check') or {}).get('block'):
                raise HTTPException(409,job['candidate_check']['block'])
            sound_id=job['source_id']
            source=service.source(sound_id)
            if job.get('source_asset') and digest(ROOT/job['source_asset'])!=job['source_sha256']:
                raise HTTPException(409,'The original upload changed.')
            candidate=candidate_path(folder,job)
            if digest(source)!=job.get('playback_sha256',job['source_sha256']) or not candidate.is_file() or digest(candidate)!=job.get('candidate_sha256',job['audio_sha256']):
                raise HTTPException(409,'The source or candidate audio changed. Reopen the preview.')
            name=', '.join(job['instruments']).capitalize()
            review_id='instrument_'+id.hex
            output=layer_storage.STORE/sound_id/('.'+review_id)
            with MODEL_LOCK:
                state=service.state(sound_id)
                if state and review_id in state.get('reviews',{}):
                    job['status']='saved'
                    write_json(folder/'job.json',job)
                    return service.catalog(sound_id)
                output.parent.mkdir(parents=True,exist_ok=True)
                refs=(state or {}).get('composition',[])
                report=measure(dict(source=str(source),candidate=str(candidate),independent=True,offset=request.offset,
                                    output=str(output),name=name,allow_partial=request.allow_partial if job['kind']=='independent_candidate' else False,
                                    siblings={ref['run']+'_'+ref['file']:str(asset(sound_id,ref))
                                              for ref in refs if asset(sound_id,ref).is_file()}))
                if report.get('block'):
                    raise HTTPException(409,report['block'])
                if not state:
                    duration,peaks=metadata(sound_id)
                    state=base_layer(service,sound_id,source,duration,peaks,'Original soundtrack')
                result=publish(service,sound_id,state,review_id,report['layers'][0]['name'],None,report,None,
                               dict(kind='Experimental partial accompaniment' if (report.get('fit') or {}).get('partial') else 'Experimental accompaniment',
                                    provider_request=job['id'],source_sha256=job['source_sha256'],
                                    candidate_sha256=job.get('candidate_sha256',job['audio_sha256']),offset=request.offset,settings=job['settings'],
                                    provider_generation_id=job.get('provider_request_id'),isolation=job.get('isolation'),
                                    human_listening_confirmed=True,
                                    fit=report.get('fit'),provider_mode=job.get('provider_mode','text-to-audio'),
                                    source_audio_uploaded=job.get('source_audio_uploaded',False),
                                    siblings_checked=report['other_correlations']))
                job.update(status='saved',layer_eligible=True,human_listening_confirmed=True)
                write_json(folder/'job.json',job)
                return result

    return api
