"""Incremental local discovery; immutable outputs and one model operation at a time."""
import hashlib, json, os, subprocess, time, uuid
from pathlib import Path
from threading import Lock
from concurrent.futures import ThreadPoolExecutor
from typing import Literal
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from backend.instruments import candidates
from backend.storage import ROOT,DATA_DIR

STORE = DATA_DIR/'separated'
SAM_MODEL = os.environ.get('JAMJAR_SAM_MODEL', 'base')
MODEL_LOCK = Lock()
MAX_AUTO_ATTEMPTS = 2
PREPARATION_POOL = ThreadPoolExecutor(max_workers=1, thread_name_prefix='layer-preparation')
PREPARATION_LOCK = Lock()
PREPARATIONS = {}
MAX_PREPARATIONS = 20

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write_json(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2))
    temporary.replace(path)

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
            data = json.loads(path.read_text())
            if data.get('root_sha256', data['source_sha256']) != root_hash: continue
            if not all((path.parent / x['file']).is_file() for x in data['layers']): continue
            result[path.parent.name] = data
        return result

    def catalog(self, sound_id, show_all=True):
        manifests, state = self.manifests(sound_id), self.state(sound_id)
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
        for ref in refs:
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
            rejected = bool(ref.get('rejected') or (
                layer['id'] == 'target' and data.get('quality', {}).get('accepted') is False))
            item['status'] = ('rejected' if rejected else 'silent' if item.get('silent') else
                              'residual' if item.get('residual') else 'extracted' if item.get('custom') else
                              'aligned' if data.get('operation') == 'aligned ingredients' else 'estimated')
            item['quality'] = data.get('quality')
            item['visible'] = not (rejected or item.get('silent'))
            item['usable'] = item['visible'] and not item['audition']
            if show_all or item['visible']:
                layers.append(item)
        revision = hashlib.sha256(json.dumps(layers,sort_keys=True).encode()).hexdigest()[:16]
        return dict(layers=layers, analysis=state, revision=revision)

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
            if existing and existing['status']=='failed' and not retry:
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
            PREPARATIONS[key] = dict(status='queued')

            def prepare():
                with PREPARATION_LOCK:
                    PREPARATIONS[key] = dict(status='running',stage='basic')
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
                            PREPARATIONS[key] = dict(status='running',stage='additional',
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
                    PREPARATIONS[key] = dict(finished, elapsed_seconds=time.perf_counter()-requested)

            PREPARATION_POOL.submit(prepare)
            return dict(PREPARATIONS[key])

    def run(self, sound_id, path, kind, prompt='', model=SAM_MODEL):
        prompt = ' '.join(prompt.lower().split())
        root_hash=digest(self.source(sound_id))
        signature = hashlib.sha256((digest(path)+kind+prompt+model).encode()).hexdigest()[:20]
        parent = STORE / sound_id
        parent.mkdir(parents=True, exist_ok=True)
        for manifest in sorted(parent.glob(signature+'*/manifest.json')):
            data = json.loads(manifest.read_text())
            if all((manifest.parent/x['file']).is_file() for x in data['layers']):
                return manifest.parent.name, data, True
        folder = parent / (signature+'_'+uuid.uuid4().hex[:8])
        env = os.environ.copy()
        env.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
        env.pop('STABILITY_API_KEY', None)
        python = ROOT / ('experiments/separation/.venv/bin/python' if kind == 'demucs' else 'experiments/sam_audio/.venv/bin/python')
        try:
            subprocess.run([str(python), str(ROOT/'backend/separation_runner.py'), str(path), str(folder),
                            kind, '--prompt', prompt, '--model', model], env=env, cwd=ROOT,
                           capture_output=True, timeout=240, check=True)
        except (OSError, subprocess.SubprocessError):
            raise HTTPException(502, 'Layer extraction failed. Your original and existing layers are safe.') from None
        manifest = folder/'manifest.json'
        data = json.loads(manifest.read_text())
        if digest(self.source(sound_id))!=root_hash:
            raise ValueError('Source changed during model processing')
        data.update(root_sha256=root_hash, parent_sound_id=sound_id,
                    input_asset=str(path.relative_to(ROOT)))
        write_json(manifest, data)
        return folder.name, data, False

    def quality(self, sound_id, path, run, data):
        if 'quality' in data: return data['quality']
        folder = STORE/sound_id/run
        result = subprocess.run([str(ROOT/'experiments/sam_audio/.venv/bin/python'),
                                 str(ROOT/'backend/audio_quality.py'), str(path),
                                 str(folder/'target.wav'), str(folder/'residual.wav')],
                                capture_output=True, check=True, timeout=30)
        data['quality'] = json.loads(result.stdout)
        write_json(folder/'manifest.json', data)
        return data['quality']

    def pending(self, sound_id, state, annotation):
        if ((self.metadata(sound_id).get('lineage') or {}).get('operation') == 'transformation + mixing'
                or not any(ref.get('background') for ref in state['composition'])):
            state.update(complete=True,next_candidate=None)
            return
        prompt = self.metadata(sound_id).get('prompt') or ''
        found = candidates(prompt, annotation, state['meaningful'])
        attempted = {x['instrument'] for x in state['attempts'] if x['status']!='running'}
        remaining = [x for x in found if x['instrument'] not in attempted]
        state.update(candidates=found, annotation_snapshot=annotation, prompt_snapshot=prompt)
        state['next_candidate'] = remaining[0] if remaining and len(attempted) < MAX_AUTO_ATTEMPTS else None
        state['complete'] = state['next_candidate'] is None

    def analyze(self, sound_id, annotation, first_pass_only=False, retry_failed=False):
        start = time.perf_counter()
        with MODEL_LOCK:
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
                attempt = dict(candidate, status='running')
                state['attempts'].append(attempt)
                self.peel(sound_id, state, attempt)
                state['total_analysis_seconds'] += time.perf_counter()-start
                self.pending(sound_id, state, annotation)
            if digest(self.source(sound_id))!=source_hash:raise ValueError('Source changed during separation')
            self.save(sound_id, state)
            return dict(**self.catalog(sound_id), cached=candidate is None)

    def peel(self, sound_id, state, attempt):
        start = time.perf_counter()
        background = next(x for x in state['composition'] if x.get('background'))
        path = STORE/sound_id/background['run']/background['file']
        try:
            run, data, cached = self.run(sound_id, path, 'sam', attempt['prompt'], 'base')
            quality = self.quality(sound_id, path, run, data)
            attempt.update(run=run, input_asset=str(path.relative_to(ROOT)), quality=quality, cached=cached,
                           inference_seconds=data['processing_seconds'], status='accepted' if quality['accepted'] else 'rejected')
            if quality['accepted']:
                target = dict(run=run, file='target.wav', name=attempt['instrument'].capitalize(), automatic=True)
                remaining = dict(run=run, file='residual.wav', background=True, automatic=True)
                state['composition'] = [x for x in state['composition'] if x != background] + [target, remaining]
        except (HTTPException, OSError, subprocess.SubprocessError, ValueError):
            attempt.update(status='failed', reason='Extraction unavailable; background preserved')
        finally:
            attempt['elapsed_seconds'] = time.perf_counter()-start

    def extract(self, sound_id, prompt, input_source):
        prompt = ' '.join(prompt.lower().split())
        if not prompt: raise HTTPException(422, 'Describe an instrument')
        with MODEL_LOCK:
            state = self.state(sound_id)
            if input_source == 'residual' and state and any(x.get('background') for x in state['composition']):
                old = next((x for x in state['manual_attempts']+state['attempts'] if x['prompt']==prompt and x['status']=='accepted'), None)
                if old: return dict(**self.catalog(sound_id), cached=True)
                background = next(x for x in state['composition'] if x.get('background'))
                previous = next((x for x in state['manual_attempts'] if x['prompt']==prompt and x.get('background')==background), None)
                if previous: return dict(**self.catalog(sound_id), cached=True, extraction=previous)
                attempt = dict(prompt=prompt, instrument=prompt, evidence='manual', background=dict(background))
                self.peel(sound_id, state, attempt)
                state['manual_attempts'].append(attempt)
                if digest(self.source(sound_id))!=state['source_sha256']:
                    raise HTTPException(409,'Source changed during extraction. Try the current reference again.')
                self.save(sound_id, state)
                return dict(**self.catalog(sound_id), cached=attempt.get('cached', False), extraction=attempt)
            if input_source=='residual':
                raise HTTPException(409,'No background layer is ready. Prepare layers or explicitly choose Original mix (audition).')
            run, data, cached = self.run(sound_id, self.source(sound_id), 'sam', prompt)
            if state:
                state['auditions'] = [x for x in state['auditions'] if x['run']!=run] + [dict(run=run, file=x['file'], audition=True) for x in data['layers']]
                self.save(sound_id, state)
            return dict(**self.catalog(sound_id), cached=cached)

def router(source, metadata=lambda _: {}, service=None):
    api = APIRouter()
    service = service or LayerService(source, metadata)
    class Analysis(BaseModel):
        annotation: str = Field(default='', max_length=10000)
    class Extraction(BaseModel):
        prompt: str = Field(min_length=1, max_length=200)
        input_source: Literal['original', 'residual'] = 'residual'
    @api.get('/api/references/{sound_id}/layers')
    def get_layers(sound_id: str, show_all: bool=False): return service.catalog(sound_id, show_all)
    @api.get('/api/references/{sound_id}/preparation')
    def preparation(sound_id: str): return service.preparation(sound_id)
    @api.post('/api/references/{sound_id}/preparation')
    def prepare(sound_id: str, request: Analysis, retry: bool=False):
        return service.preparation(sound_id,request.annotation,enqueue=True,retry=retry)
    @api.post('/api/references/{sound_id}/analyze')
    def analyze(sound_id: str, request: Analysis): return service.analyze(sound_id, request.annotation)
    @api.post('/api/references/{sound_id}/separate')
    def separate(sound_id: str):
        with MODEL_LOCK:
            _, _, cached = service.run(sound_id, source(sound_id), 'demucs')
            return dict(**service.catalog(sound_id), cached=cached)
    @api.post('/api/references/{sound_id}/extract')
    def extract(sound_id: str, request: Extraction): return service.extract(sound_id, request.prompt, request.input_source)
    @api.get('/api/references/{sound_id}/layers/{run}/{filename}')
    def media(sound_id: str, run: str, filename: str):
        manifest = service.manifests(sound_id).get(run)
        if not manifest or not any(x['file']==filename for x in manifest['layers']):
            raise HTTPException(404, 'Unknown layer')
        return FileResponse(STORE/sound_id/run/filename, media_type='audio/wav')
    return api
