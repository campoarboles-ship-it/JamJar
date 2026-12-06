import hashlib,json,subprocess,time,uuid
from datetime import datetime,timezone
from threading import Lock
from typing import Literal
from fastapi import APIRouter,HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel,Field
from backend.layers import LayerService,ROOT,STORE,digest,write_json
from backend.instruments import mentions
from backend.compatibility import assess
from backend.storage import DATA_DIR

LOCK=Lock(); DIRECTORY=DATA_DIR/'combinations'
DEFAULT_DURATION_SECONDS = 15

def resolve_target(requested, parents, timing_anchor, row, project_default=DEFAULT_DURATION_SECONDS):
    """Use an explicit target, then a saved mix target, then the workspace default."""
    if requested is not None:
        return requested
    ordered = ([timing_anchor] if timing_anchor in parents else []) + [id for id in parents if id != timing_anchor]
    for id in ordered:
        render = ((row(id).get('lineage') or {}).get('render') or {})
        target = render.get('duration_target')
        if isinstance(target, (int,float)) and 3 <= target <= 60:
            return target
    return project_default

class Component(BaseModel):
    sound_id:str
    layer_id:str
    delay_seconds:float=Field(default=0,ge=-2,le=2)
    desync:bool=False
class Request(BaseModel):
    components:list[Component]=Field(min_length=2,max_length=24)
    mode:Literal['close','balanced','creative']='balanced'
    annotations:dict[str,str]=Field(default_factory=dict)
    timing_anchor:str|None=None
    harmonic_anchor:str|None=None
    bpm:dict[str,float]=Field(default_factory=dict)
    time_factors:dict[str,float]=Field(default_factory=dict)
    offsets:dict[str,float]=Field(default_factory=dict)
    region_start:float=Field(default=0,ge=0,le=10)
    region_seconds:float|None=Field(default=None,ge=3,le=60)
    target_duration_seconds:float|None=Field(default=None,ge=3,le=60)
    project_duration_seconds:float=Field(default=DEFAULT_DURATION_SECONDS,ge=3,le=60)
    extend_loop:bool=False
    keys:dict[str,dict]=Field(default_factory=dict)
    preserve_pitch:bool=False
class SaveRequest(BaseModel):
    name:str=Field(default='New combination',min_length=1,max_length=100)
class Prepare(BaseModel):
    annotation:str=Field(default='',max_length=10000)

def router(row,public,register,service=None):
    api=APIRouter(); service=service or LayerService(lambda id: ROOT/row(id)['path'],row)
    @api.post('/api/combinations/prepare/{sound_id}')
    def prepare(sound_id:str,request:Prepare,show_all:bool=False,include_estimates:bool=True):
        start=time.perf_counter(); result=service.catalog(sound_id)
        preparation=service.preparation(sound_id,request.annotation,enqueue=True)
        catalog=service.catalog(sound_id,show_all=show_all)
        layers=catalog['layers']
        wanted={m[1] for m in mentions(request.annotation)}
        atmosphere=any(x in request.annotation.lower() for x in ('atmosphere','ambience','ambient','texture','background'))
        for x in layers:
            labels={m[1] for m in mentions(x['name'])}
            x['suggested']=(atmosphere if x.get('residual') else bool(labels&wanted)) and x['usable']
            x['suggestion_reason']='Your notes mention '+(', '.join(labels&wanted) if not x['residual'] else 'atmosphere or background') if x['suggested'] else ''
        missing=wanted-{m[1] for x in layers if x['usable'] for m in mentions(x['name'])}
        diagnostics=[f'{name}: no reliable dedicated layer is available. Choose another layer only after listening.' for name in sorted(missing)]
        analysis=result.get('analysis') or {}
        diagnostics += [a['instrument']+': extraction '+a['status'] for a in analysis.get('attempts',[]) if a['status']!='accepted']
        estimates=None
        if include_estimates and preparation['status']=='completed':
            try:
                inspected=subprocess.run([str(ROOT/'backend/.combine-venv/bin/python'),str(ROOT/'backend/combine_runner.py'),'--inspect',str(ROOT/row(sound_id)['path'])],capture_output=True,timeout=60)
                estimates=json.loads(inspected.stdout) if inspected.returncode==0 else None
            except (OSError,ValueError,subprocess.SubprocessError):
                pass
        return dict(layers=layers,revision=catalog['revision'],diagnostics=diagnostics,estimates=estimates,preparation=preparation,preparation_seconds=time.perf_counter()-start)
    @api.post('/api/combinations')
    def combine(request:Request, preview_only:bool=False):
        with LOCK:
            components=[]; parents=sorted({x.sound_id for x in request.components})
            if len(parents)<2: raise HTTPException(422,'Choose parts from at least two references.')
            for anchor in (request.timing_anchor,request.harmonic_anchor):
                if anchor and anchor not in parents: raise HTTPException(422,'The leading reference must contribute an ingredient.')
            if any(not 40<=v<=240 for v in request.bpm.values()) or any(v not in (.5,1,2) for v in request.time_factors.values()) or any(not -2<=v<=2 for v in request.offsets.values()): raise HTTPException(422,'Invalid timing correction')
            if len({(x.sound_id,x.layer_id) for x in request.components})!=len(request.components): raise HTTPException(422,'Duplicate layer')
            for choice in sorted(request.components,key=lambda x:(x.sound_id,x.layer_id)):
                layers=service.catalog(choice.sound_id)['layers']
                layer=next((x for x in layers if x['id']==choice.layer_id),None)
                if not layer or not layer['usable']: raise HTTPException(422,'Choose a usable layer and rebuild. A selected layer may have changed.')
                run,filename=layer['audio_url'].split('/')[-2:]; path=STORE/choice.sound_id/run/filename
                components.append(dict(sound_id=choice.sound_id,layer_id=choice.layer_id,name=layer['name'],path=str(path),source_path=str(ROOT/row(choice.sound_id)['path']),sha256=digest(path),residual=layer['residual'],silent=layer['silent'],duration=layer['duration'],delay_seconds=choice.delay_seconds,desync=choice.desync,annotation=request.annotations.get(choice.sound_id,''),parent_title=row(choice.sound_id)['title']))
            recipe=request.model_dump()
            recipe['target_duration_seconds'] = resolve_target(request.target_duration_seconds,parents,request.timing_anchor,row,request.project_duration_seconds)
            recipe['region_seconds'] = request.region_seconds or recipe['target_duration_seconds']
            for correction in request.keys.values():
                if correction.get('tonic') not in range(12) or correction.get('mode') not in ('major','minor'): raise HTTPException(422,'Choose a valid key and mode.')
            estimates={}
            for p in components:
                if p['sound_id'] in estimates:continue
                try:
                    inspected=subprocess.run([str(ROOT/'backend/.combine-venv/bin/python'),str(ROOT/'backend/combine_runner.py'),'--inspect',p['source_path']],capture_output=True,check=True,timeout=60)
                    estimates[p['sound_id']]=json.loads(inspected.stdout)
                except (OSError,ValueError,subprocess.SubprocessError):raise HTTPException(502,'Analysis unavailable. Your recipe is retained; try again.') from None
            compatibility=assess(components,estimates,recipe)
            if preview_only:return compatibility
            signature=hashlib.sha256(json.dumps(dict(components=components,recipe=recipe,version=6),sort_keys=True).encode()).hexdigest()[:24]
            folder=DIRECTORY/signature; cached=(folder/'result.json').exists()
            if not cached:
                folder.mkdir(parents=True,exist_ok=True)
                write_json(folder/'job.json',dict(components=components,parents=parents,mode=request.mode,recipe=recipe,compatibility=compatibility))
                try: subprocess.run([str(ROOT/'backend/.combine-venv/bin/python'),str(ROOT/'backend/combine_runner.py'),str(folder)],check=True,capture_output=True,timeout=240)
                except subprocess.CalledProcessError as error:
                    if b'Not enough common audio' in error.stderr:
                        raise HTTPException(422,'Less than three seconds overlap. Move the region earlier or reduce the source offsets.') from None
                    raise HTTPException(502,'Could not render these layers. Your recipe is retained. Try a shorter region.') from None
                except (OSError,subprocess.TimeoutExpired):
                    raise HTTPException(502,'The local renderer is unavailable or timed out. Your recipe is retained.') from None
            result=json.loads((folder/'result.json').read_text())
            return dict(id=signature,audio_url=f'/api/combinations/{signature}/audio',cached=cached,**result)
    def folder_for(id):
        if len(id)!=24 or any(c not in '0123456789abcdef' for c in id): raise HTTPException(404,'Unknown combination')
        folder=DIRECTORY/id
        if not (folder/'result.json').exists(): raise HTTPException(404,'Unknown combination')
        return folder
    @api.get('/api/combinations/{id}/audio')
    def audio(id:str): return FileResponse(folder_for(id)/'mix.wav',media_type='audio/wav')
    @api.post('/api/combinations/{id}/save')
    def save(id:str, request:SaveRequest=SaveRequest()):
        with LOCK:
            folder=folder_for(id); result=json.loads((folder/'result.json').read_text()); sound_id='combined_'+id
            try: return public(row(sound_id))
            except HTTPException as error:
                if error.status_code!=404: raise
            description=' + '.join(x['name']+' from '+x['parent_title'] for x in result['components'])
            item=dict(id=sound_id,title=request.name.strip() or 'New combination',description=description,tags='Combined · Selected layers',path=str((folder/'mix.wav').relative_to(ROOT)),fixture=False,prompt='',provenance='Mixed locally · '+description,
                      lineage=dict(operation='transformation + mixing',parents=result['parents'],components=result['components'],mode=result['mode'],recipe=result.get('recipe'),combination_id=id,processing_version=result['processing_version']),created_at=datetime.now(timezone.utc).isoformat())
            item['lineage']['render']={key:result.get(key) for key in ('timing_anchor','harmonic_anchor','mix_gain','region_start','duration','duration_target','excerpt_type','warnings')}
            item['lineage']['compatibility']=result.get('compatibility')
            if any(row(id).get('simulated') or (row(id).get('lineage') or {}).get('simulated') for id in result['parents']):
                item['lineage']['simulated']=True
                item['provenance']='Mixed locally from simulated audio · '+description
            # Register exact aligned ingredients as cached layers; no new model needed.
            target=STORE/sound_id/'combined'; target.mkdir(parents=True,exist_ok=True)
            import shutil
            layers=[]
            for i,part in enumerate(result['components']):
                path=target/f'part_{i}.wav'
                if not path.exists(): shutil.copyfile(folder/f'part_{i}.wav',path)
                layers.append(dict(id=f'part_{i}',name=part['name'],file=path.name,duration=result['duration'],silent=False,relative_db=0,custom=False,residual=part['residual'],peaks=[],sha256=digest(path)))
            write_json(target/'manifest.json',dict(source_sha256=digest(folder/'mix.wav'),operation='aligned ingredients',model='combine-1',processing_seconds=0,layers=layers))
            write_json(target.parent/'analysis.json',dict(source_sha256=digest(folder/'mix.wav'),composition=[dict(run='combined',file=x['file'],automatic=True) for x in layers],auditions=[],meaningful=[x['name'].lower() for x in layers],attempts=[],manual_attempts=[],complete=True,next_candidate=None))
            register(item); return public(row(sound_id))
    return api
