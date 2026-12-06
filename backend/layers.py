"""Incremental local discovery; immutable outputs and one model operation at a time."""
import hashlib, json, os, subprocess, time, uuid
from pathlib import Path
from threading import Lock
from concurrent.futures import ThreadPoolExecutor
from typing import Literal
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from backend.instruments import candidates, mentions
from backend.sam_worker import SAM_WORKER
from backend.storage import ROOT,DATA_DIR

STORE = DATA_DIR/'separated'
SAM_MODEL = os.environ.get('JAMJAR_SAM_MODEL', 'base')
if SAM_MODEL not in ('base','small'):
    raise ValueError('JAMJAR_SAM_MODEL must be base or small')
MODEL_LOCK = Lock()
MAX_AUTO_ATTEMPTS = 2
PREPARATION_POOL = ThreadPoolExecutor(max_workers=1, thread_name_prefix='layer-preparation')
PREPARATION_LOCK = Lock()
PREPARATIONS = {}
MAX_PREPARATIONS = 20
SAM_CACHE_SETTINGS = dict(seed=42,solver='midpoint',step_size=1/16,decode_chunk_size=50,noise='explicit-key')
SAM_CACHE_VERSION = 'sam-v2-keyed-noise-signal-v1'
SAM_PERSIST = os.environ.get('JAMJAR_SAM_PERSIST','1')!='0'
SAM_FILES = {'target':'target.wav','residual':'residual.wav'}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write_json(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2))
    temporary.replace(path)


def complete_sam_pair(folder, data):
    layers = data.get('layers',[])
    return (len(layers)==2 and {stem['id']:stem['file'] for stem in layers}==SAM_FILES
            and all((folder/filename).is_file() for filename in SAM_FILES.values()))

class LayerService:
    def __init__(self, source, metadata=lambda _: {}):
        self.source, self.metadata = source, metadata

    def state(self, sound_id):
        path = STORE / sound_id / 'analysis.json'
        if path.exists():
            state = json.loads(path.read_text())
            if state['source_sha256'] == digest(self.source(sound_id)):
                return state
        return None

    def save(self, sound_id, state):
        write_json(STORE / sound_id / 'analysis.json', state)

    def manifests(self, sound_id):
        root_hash = digest(self.source(sound_id))
        result = {}
        for path in sorted((STORE / sound_id).glob('*/manifest.json')):
            if path.parent.name.startswith('.'):
                continue
            data = json.loads(path.read_text())
            if data.get('root_sha256', data['source_sha256']) != root_hash: continue
            if not all((path.parent / x['file']).is_file() for x in data['layers']): continue
            result[path.parent.name] = data
        return result

    def catalog(self, sound_id, show_all=True):
        state = self.state(sound_id)
        manifests = self.manifests(sound_id)
        refs = list(state['composition'] + state.get('auditions', [])) if state else []
        if not state:
            for run, data in manifests.items():
                if data['source_sha256'] != digest(self.source(sound_id)): continue
                refs.extend(dict(run=run, file=x['file']) for x in data['layers'])
        if state:
            for attempt in state.get('attempts', []) + state.get('manual_attempts', []):
                if attempt.get('status') == 'rejected' and attempt.get('run'):
                    refs.append(dict(run=attempt['run'], file='target.wav', rejected=True, audition=True))
        layers = []
        seen = set()
        for ref in refs:
            identity = (ref['run'],ref['file'])
            if identity in seen:
                continue
            seen.add(identity)
            data = manifests.get(ref['run'])
            if not data:
                if show_all:
                    refs_id = ref['run']+'_'+Path(ref['file']).stem
                    layers.append(dict(id=refs_id,name=ref.get('name') or Path(ref['file']).stem,
                                       status='unavailable',visible=False,usable=False,audio_url=None))
                continue
            layer = next((x for x in data['layers'] if x['file'] == ref['file']), None)
            if not layer: continue
            item = dict(layer)
            item.update(id=ref['run']+'_'+layer['id'],
                        audio_url=f'/api/references/{sound_id}/layers/{ref["run"]}/{layer["file"]}')
            if ref.get('background') or layer['id'] == 'other':
                item.update(name='Background / Other', residual=True)
            if ref.get('name'): item['name'] = ref['name']
            item['automatic'] = bool(ref.get('automatic'))
            item['audition'] = bool(ref.get('audition', layer.get('custom', False) and not ref.get('automatic')))
            review = ref.get('manual_review')
            rejected = not review and bool(ref.get('rejected') or (
                layer['id'] == 'target' and data.get('quality', {}).get('accepted') is False))
            item['status'] = ('experimental' if review else 'rejected' if rejected else 'silent' if item.get('silent') else
                              'residual' if item.get('residual') else 'extracted' if item.get('custom') else
                              'aligned' if data.get('operation') == 'aligned ingredients' else 'estimated')
            item['quality'] = data.get('quality')
            if review:
                item['review_id'] = ref['run']
                item['manual_review'] = review
            item['visible'] = not (rejected or item.get('silent'))
            item['usable'] = item['visible'] and not item['audition']
            if show_all or item['visible']:
                layers.append(item)
        revision = hashlib.sha256(json.dumps(layers,sort_keys=True).encode()).hexdigest()[:16]
        active = {(ref['run'], ref['file']) for ref in (state or {}).get('composition',[])}
        added = [key for key,ref in (state or {}).get('search_selections',{}).items()
                 if (ref['run'],ref['file']) in active]
        return dict(layers=layers, analysis=state, revision=revision, search_additions=added)

    def preparation(self, sound_id, annotation='', enqueue=False, retry=False):
        path = self.source(sound_id)
        key = (sound_id, path, digest(path))
        with PREPARATION_LOCK:
            existing = PREPARATIONS.get(key)
            if existing and existing['status'] in ('queued', 'running'):
                return dict(existing)
            catalog = self.catalog(sound_id)
            ready = any(layer.get('usable') for layer in catalog['layers']) or (
                catalog['analysis'] and any(layer.get('audio_url') and not layer.get('audition')
                                            for layer in catalog['layers'])
            )
            state = catalog['analysis']
            if state:
                self.pending(sound_id,state,annotation or state.get('annotation_snapshot',''))
            needs_discovery = bool(state and state.get('next_candidate')) or bool(
                not state and ready and candidates(self.metadata(sound_id).get('prompt'),annotation,
                    {layer['name'].lower() for layer in catalog['layers'] if layer.get('usable')}))
            interrupted = bool(state and any(a['status']=='running' for a in state.get('attempts',[])))
            if existing and existing['status'] in ('failed','cancelled') and not retry:
                return dict(existing)
            if ready and not (needs_discovery or interrupted) and not (
                retry and state and any(a['status']=='failed' for a in state.get('attempts',[]))
            ):
                return dict(existing or {}, status='completed',cached=True)
            if not enqueue:
                if interrupted:
                    return dict(status='failed',detail='Discovery was interrupted. Retry to continue from the cached layers.')
                return dict(existing or {'status':'idle'})
            if sum(job['status'] in ('queued','running') for job in PREPARATIONS.values()) >= MAX_PREPARATIONS:
                return dict(status='failed', detail='The local layer queue is full. Retry when it clears.')
            requested = time.perf_counter()
            queued = dict(status='queued')
            PREPARATIONS[key] = queued

            def prepare():
                queue_seconds = time.perf_counter()-requested
                with PREPARATION_LOCK:
                    if PREPARATIONS.get(key) is not queued:
                        return
                    PREPARATIONS[key] = dict(status='running',stage='basic',queue_seconds=queue_seconds)
                try:
                    if digest(path)!=key[2]:
                        raise ValueError('Source changed before preparation')
                    result = self.analyze(sound_id, annotation, first_pass_only=True)
                    cached=result['cached']
                    state=result.get('analysis')
                    baseline_failures=sum(a['status']=='failed' for a in (state or {}).get('attempts',[]))
                    for step in range(MAX_AUTO_ATTEMPTS):
                        if not state or state['complete'] and not (retry and step==0 and baseline_failures):
                            break
                        with PREPARATION_LOCK:
                            PREPARATIONS[key] = dict(status='running',stage='additional',queue_seconds=queue_seconds,
                                candidate=(state.get('next_candidate') or {}).get('instrument'))
                        if digest(path)!=key[2]:
                            raise ValueError('Source changed during preparation')
                        result=self.analyze(sound_id,annotation or state.get('annotation_snapshot',''),retry_failed=retry and step==0)
                        state=result['analysis']
                        cached=cached and result['cached']
                    if sum(a['status']=='failed' for a in (state or {}).get('attempts',[]))>baseline_failures or (
                        retry and any(a['status']=='failed' for a in (state or {}).get('attempts',[]))
                    ):
                        raise ValueError('Additional instrument search failed')
                    finished = dict(status='completed',cached=cached)
                except Exception:
                    finished = dict(status='failed', detail='Layer preparation stopped. Your original and any prepared layers are safe. Retry to continue.')
                with PREPARATION_LOCK:
                    PREPARATIONS[key] = dict(finished, elapsed_seconds=time.perf_counter()-requested,
                                             queue_seconds=queue_seconds)

            PREPARATION_POOL.submit(prepare)
            return dict(PREPARATIONS[key])

    def cancel_preparation(self, sound_id):
        path = self.source(sound_id)
        key = (sound_id, path, digest(path))
        with PREPARATION_LOCK:
            job = PREPARATIONS.get(key)
            if not job or job['status'] != 'queued':
                raise HTTPException(409, 'Only a queued preparation can be cancelled.')
            PREPARATIONS[key] = dict(status='cancelled',detail='Layer preparation cancelled.')
            return PREPARATIONS[key]

    def run(self, sound_id, path, kind, prompt='', model=SAM_MODEL):
        prompt = ' '.join(prompt.lower().split())
        if kind == 'demucs':
            model = 'base'  # Preserve the standard-stem cache across SAM model changes.
        root_hash = digest(self.source(sound_id))
        input_hash = digest(path)
        legacy_key = input_hash+kind+prompt+model
        key = legacy_key
        if kind == 'sam':
            key += json.dumps([SAM_CACHE_VERSION,SAM_CACHE_SETTINGS],sort_keys=True)
        signature = hashlib.sha256(key.encode()).hexdigest()[:20]
        parent = STORE / sound_id
        parent.mkdir(parents=True, exist_ok=True)
        manifests = sorted(parent.glob(signature+'*/manifest.json'))
        for manifest in manifests:
            data = json.loads(manifest.read_text())
            if data['source_sha256'] != input_hash or data.get('root_sha256',root_hash) != root_hash:
                continue
            if kind == 'sam' and (data['model'] != f'sam-audio-{model}-fp16'
                    or data.get('prompt') != prompt
                    or data.get('settings') != SAM_CACHE_SETTINGS
                    or data.get('cache_version') != SAM_CACHE_VERSION):
                continue
            if kind=='sam' and not complete_sam_pair(manifest.parent,data):
                continue
            if all((manifest.parent/x['file']).is_file() and
                    (not x.get('sha256') or digest(manifest.parent/x['file']) == x['sha256']) for x in data['layers']):
                return manifest.parent.name, data, True
        folder = parent / (signature+'_'+uuid.uuid4().hex[:8])
        staging = folder.with_name('.'+folder.name)
        env = os.environ.copy()
        env.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
        env.pop('STABILITY_API_KEY', None)
        python = ROOT / ('experiments/separation/.venv/bin/python' if kind == 'demucs' else 'experiments/sam_audio/.venv/bin/python')
        dispatched = time.perf_counter()
        dispatch_timings = {}
        try:
            if kind=='sam' and SAM_PERSIST:
                dispatch_timings = SAM_WORKER.run(path,staging,prompt,model,env,explicit_noise=True)
            else:
                args = [str(python),str(ROOT/'backend/separation_runner.py'),str(path),str(staging),
                        kind,'--prompt',prompt,'--model',model]
                if kind=='sam':
                    args.append('--explicit-noise')
                subprocess.run(args,env=env,cwd=ROOT,capture_output=True,timeout=240,check=True)
        except (OSError, ValueError, subprocess.SubprocessError):
            raise HTTPException(502, 'Layer extraction failed. Your original and existing layers are safe.') from None
        manifest = staging/'manifest.json'
        if not manifest.is_file():
            raise HTTPException(502,'The model finished without a result manifest.')
        data = json.loads(manifest.read_text())
        if digest(self.source(sound_id))!=root_hash or digest(path)!=input_hash or data['source_sha256']!=input_hash:
            raise HTTPException(409, 'Source changed during model processing.')
        if kind == 'sam':
            if not complete_sam_pair(staging,data):
                raise HTTPException(502,'SAM did not return both WAVs. The background layer is preserved.')
            if data.get('settings') != SAM_CACHE_SETTINGS:
                raise HTTPException(502, 'SAM inference settings do not match the expected version.')
            data.update(cache_version=SAM_CACHE_VERSION)
            data['timings']['process_overhead_seconds'] = max(0, time.perf_counter()-dispatched-data['processing_seconds'])
            data['timings'].update(dispatch_timings)
        data.update(root_sha256=root_hash, parent_sound_id=sound_id,
                    input_asset=str(path.relative_to(ROOT)))
        write_json(manifest, data)
        staging.rename(folder)
        return folder.name, data, False

    def quality(self, sound_id, path, run, data):
        quality=data.get('quality')
        if quality and (not quality['accepted'] or quality.get('signal_check_version')==2):
            return quality
        folder = STORE/sound_id/run
        result = subprocess.run([str(ROOT/'experiments/sam_audio/.venv/bin/python'),
                                 str(ROOT/'backend/audio_quality.py'), str(path),
                                 str(folder/'target.wav'), str(folder/'residual.wav')],
                                capture_output=True, check=True, timeout=30)
        data['quality'] = json.loads(result.stdout)
        write_json(folder/'manifest.json', data)
        return data['quality']

    def demucs_other(self, sound_id, state):
        manifests=self.manifests(sound_id)
        runs={run for run,data in manifests.items() if data['model']=='htdemucs_6s'
              and any(layer['id']=='other' and layer['file']=='other.wav' for layer in data['layers'])}
        active=next((ref for ref in state['composition'] if ref.get('background')
                     and ref['file']=='other.wav' and ref['run'] in runs),None)
        if active:
            return active
        return dict(run=min(runs),file='other.wav') if runs else None

    def pending(self, sound_id, state, annotation):
        if ((self.metadata(sound_id).get('lineage') or {}).get('operation') == 'transformation + mixing'
                or not any(ref.get('background') and ref.get('file')=='other.wav' for ref in state['composition'])):
            state.update(complete=True,next_candidate=None)
            return
        prompt = self.metadata(sound_id).get('prompt') or ''
        found = candidates(prompt, annotation, state['meaningful'])
        # Preserve published discoveries and historical outcomes when the engine changes.
        # An explicit repeat of a rejected search uses the current cache version.
        attempted = {x['instrument'] for x in state['attempts'] if x['status']!='running'}
        remaining = [x for x in found if x['instrument'] not in attempted]
        state.update(candidates=found, annotation_snapshot=annotation, prompt_snapshot=prompt)
        state['next_candidate'] = remaining[0] if remaining and len(attempted) < MAX_AUTO_ATTEMPTS else None
        state['complete'] = state['next_candidate'] is None

    def analyze(self, sound_id, annotation, first_pass_only=False, retry_failed=False):
        start = time.perf_counter()
        with MODEL_LOCK:
            lock_wait = time.perf_counter()-start
            source_hash=digest(self.source(sound_id))
            state = self.state(sound_id)
            if state is None:
                run, data, cached = self.run(sound_id, self.source(sound_id), 'demucs')
                composition = [dict(run=run, file=x['file'], background=x['id']=='other', automatic=True) for x in data['layers']]
                state = dict(source_sha256=digest(self.source(sound_id)), composition=composition, auditions=[],
                             meaningful=[x['id'] for x in data['layers'] if x['id']!='other' and not x['silent'] and x['relative_db'] >= -35],
                             attempts=[], manual_attempts=[], first_layers_seconds=time.perf_counter()-start,
                             demucs_seconds=data['processing_seconds'], demucs_cached=cached,
                             total_analysis_seconds=time.perf_counter()-start)
                for old_run, old in self.manifests(sound_id).items():
                    if old['model'].startswith('sam') and old['source_sha256']==state['source_sha256']:
                        state['auditions'].extend(dict(run=old_run, file=x['file'], audition=True) for x in old['layers'])
                self.pending(sound_id, state, annotation)
                if digest(self.source(sound_id))!=source_hash:raise ValueError('Source changed during separation')
                self.save(sound_id, state)
                return dict(**self.catalog(sound_id), cached=cached)
            if first_pass_only:
                self.pending(sound_id,state,annotation or state.get('annotation_snapshot',''))
                return dict(layers=self.catalog(sound_id)['layers'], analysis=state, cached=True)
            state['attempts']=[a for a in state['attempts'] if a['status']!='running' and
                               not (retry_failed and a['status']=='failed')]
            self.pending(sound_id, state, annotation)
            candidate = state['next_candidate']
            if candidate:
                attempt = dict(candidate, status='running', model_queue_seconds=lock_wait)
                state['attempts'].append(attempt)
                self.peel(sound_id, state, attempt)
                state['total_analysis_seconds'] += time.perf_counter()-start
                self.pending(sound_id, state, annotation)
            if digest(self.source(sound_id))!=source_hash:raise ValueError('Source changed during separation')
            self.save(sound_id, state)
            return dict(**self.catalog(sound_id), cached=candidate is None)

    def peel(self, sound_id, state, attempt):
        start = time.perf_counter()
        background = self.demucs_other(sound_id,state)
        if not background:
            attempt.update(status='failed',reason='No Demucs Other stem is available to search.')
            return
        can_replace=background in state['composition']
        path = STORE/sound_id/background['run']/background['file']
        attempt.update(source_label='Background / Other',model=SAM_MODEL,settings=SAM_CACHE_SETTINGS,
                       cache_version=SAM_CACHE_VERSION,
                       input_url=f'/api/references/{sound_id}/layers/{background["run"]}/{background["file"]}')
        try:
            run, data, cached = self.run(sound_id, path, 'sam', attempt['prompt'], SAM_MODEL)
            if not complete_sam_pair(STORE/sound_id/run,data):
                raise HTTPException(502,'SAM did not return both WAVs. The background layer is preserved.')
            quality = self.quality(sound_id, path, run, data)
            if quality.get('failure_code') == 'empty_target':
                retry_prompt = f"solo {attempt['instrument']} playing clearly"
                if retry_prompt != attempt['prompt']:
                    attempt['retry_prompt'] = retry_prompt
                    try:
                        retry_run, retry_data, retry_cached = self.run(
                            sound_id, path, 'sam', retry_prompt, SAM_MODEL)
                        retry_quality = self.quality(sound_id, path, retry_run, retry_data)
                        attempt['retry_quality'] = retry_quality
                        if retry_quality['accepted']:
                            run, data, cached, quality = retry_run, retry_data, retry_cached, retry_quality
                    except (HTTPException, OSError, ValueError, subprocess.SubprocessError):
                        attempt['retry_failed'] = True
            from backend.search_layers import matching_layer
            try:
                match=matching_layer(self,sound_id,path,STORE/sound_id/run/'target.wav',quality)
            except HTTPException:
                match=None
            if match:
                quality=dict(quality,accepted=False,reason='Estimated target matches an existing dedicated layer')
                attempt['matching_layer']=match
            attempt.update(run=run, input_asset=str(path.relative_to(ROOT)), quality=quality, cached=cached,
                           cache_version=data.get('cache_version',SAM_CACHE_VERSION),
                           timings=data.get('timings',{}),
                           inference_seconds=data.get('timings',{}).get('inference_seconds',data['processing_seconds']),
                           status='accepted' if quality['accepted'] and can_replace else 'audition' if quality['accepted'] else 'rejected')
            if quality['accepted'] and can_replace:
                target = dict(run=run, file='target.wav', name=attempt['instrument'].capitalize(), automatic=True)
                remaining = dict(run=run, file='residual.wav', background=True, automatic=True)
                state['composition'] = [x for x in state['composition'] if x != background] + [target, remaining]
            elif quality['accepted']:
                state['auditions'] = [x for x in state['auditions'] if x['run']!=run] + [
                    dict(run=run,file=x['file'],audition=True) for x in data['layers']]
        except HTTPException as error:
            attempt.update(status='failed', reason=error.detail)
        except (OSError, subprocess.SubprocessError, ValueError):
            attempt.update(status='failed', reason='Extraction unavailable; background preserved')
        finally:
            attempt['elapsed_seconds'] = time.perf_counter()-start

    def extract(self, sound_id, prompt, input_source):
        prompt = ' '.join(prompt.lower().split())
        if not prompt:
            raise HTTPException(422,'Describe an instrument.')
        if input_source!='residual':
            raise HTTPException(422,'SAM only searches the Demucs Background / Other stem.')
        with MODEL_LOCK:
            state = self.state(sound_id)
            if not state or not self.demucs_other(sound_id,state):
                raise HTTPException(409,'Prepare the Demucs Background / Other stem before searching.')
            old=next((attempt for attempt in state['manual_attempts']+state['attempts']
                      if attempt.get('prompt')==prompt and attempt['status']=='accepted'),None)
            if old:
                catalog=self.catalog(sound_id)
                if any(layer['id']==old.get('run','')+'_target' and layer['usable'] for layer in catalog['layers']):
                    return dict(**catalog,cached=True,extraction=dict(old,cached=True))
            attempt=dict(prompt=prompt,instrument=prompt,evidence='manual')
            self.peel(sound_id,state,attempt)
            state['manual_attempts']=[item for item in state['manual_attempts']
                                      if item.get('run')!=attempt.get('run') or item.get('prompt')!=prompt]+[attempt]
            if digest(self.source(sound_id))!=state['source_sha256']:
                raise HTTPException(409,'Source changed during extraction. Try the current reference again.')
            self.save(sound_id,state)
            return dict(**self.catalog(sound_id),cached=attempt.get('cached',False),extraction=attempt)


def router(source, metadata=lambda _: {}, service=None):
    api = APIRouter()
    service = service or LayerService(source, metadata)
    class Analysis(BaseModel):
        annotation: str = Field(default='', max_length=10000)
    class Extraction(BaseModel):
        prompt: str = Field(min_length=1, max_length=200)
        input_source: Literal['original', 'residual', 'stem'] = 'residual'
        layer_id: str | None = Field(default=None,max_length=160)
    @api.get('/api/references/{sound_id}/layers')
    def get_layers(sound_id: str, show_all: bool=False): return service.catalog(sound_id, show_all)
    @api.post('/api/references/{sound_id}/instrument-suggestions')
    def instrument_suggestions(sound_id: str, request: Analysis):
        usable = {instrument for layer in service.catalog(sound_id,show_all=False)['layers']
                  if layer['usable'] and not layer.get('residual')
                  for _,instrument,_ in mentions(layer['name'])}
        return list(dict.fromkeys(instrument for _,instrument,_ in mentions(request.annotation)
                                  if instrument in usable))[:8]
    @api.get('/api/references/{sound_id}/preparation')
    def preparation(sound_id: str): return service.preparation(sound_id)
    @api.post('/api/references/{sound_id}/preparation')
    def prepare(sound_id: str, request: Analysis, retry: bool=False):
        return service.preparation(sound_id,request.annotation,enqueue=True,retry=retry)
    @api.delete('/api/references/{sound_id}/preparation')
    def cancel_preparation(sound_id: str): return service.cancel_preparation(sound_id)
    @api.post('/api/references/{sound_id}/analyze')
    def analyze(sound_id: str, request: Analysis): return service.analyze(sound_id, request.annotation)
    @api.post('/api/references/{sound_id}/separate')
    def separate(sound_id: str):
        with MODEL_LOCK:
            _, _, cached = service.run(sound_id, source(sound_id), 'demucs')
            return dict(**service.catalog(sound_id), cached=cached)
    @api.post('/api/references/{sound_id}/extract')
    def extract(sound_id: str, request: Extraction):
        return service.extract(sound_id, request.prompt, request.input_source)
    @api.get('/api/references/{sound_id}/layers/{run}/{filename}')
    def media(sound_id: str, run: str, filename: str):
        manifest = service.manifests(sound_id).get(run)
        if not manifest or not any(x['file']==filename for x in manifest['layers']):
            raise HTTPException(404, 'Unknown layer')
        return FileResponse(STORE/sound_id/run/filename, media_type='audio/wav')
    from backend.layer_review import attach
    attach(api,service)
    from backend.search_layers import attach as attach_search_layers
    attach_search_layers(api,service)
    return api
