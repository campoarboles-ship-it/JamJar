"""Add exact cached SAM audio and retire the overlapping source layers."""
import json
from pathlib import Path
import shutil
from typing import Literal
import uuid

from fastapi import HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import backend.layers as storage
from backend.layers import MODEL_LOCK, digest, write_json
from backend.layer_review import asset, measure


class LayerName(BaseModel):
    name: str = Field(min_length=1,max_length=120)


LABELS = {'input':'search input','target':'estimated target','residual':'remaining audio'}
Choice = Literal['input','target','residual']


def identity(ref):
    return ref['run'],ref['file']


def find_attempt(service,sound_id,run):
    state=service.state(sound_id)
    if not state:
        raise HTTPException(404,'Prepare layers before adding search audio.')
    attempt=next((item for item in state.get('attempts',[])+state.get('manual_attempts',[])
                  if item.get('run')==run),None)
    if not attempt or Path(run).name!=run:
        raise HTTPException(404,'Unknown SAM search.')
    path=storage.STORE/sound_id/run/'manifest.json'
    if not path.is_file():
        raise HTTPException(404,'The saved search files are unavailable.')
    manifest=json.loads(path.read_text())
    if not manifest['model'].startswith('sam-audio') or manifest.get('root_sha256',state['source_sha256'])!=state['source_sha256']:
        raise HTTPException(404,'The search belongs to a different source version.')
    return state,attempt,manifest


def files_for(service,sound_id,run,choice,state,attempt,manifest):
    root=service.source(sound_id)
    if choice=='input':
        if manifest['source_sha256']==state['source_sha256']:
            return root
        hint=attempt.get('input_asset') or attempt.get('input_url') or manifest.get('input_asset') or ''
        parts=hint.split('/')[-2:]
        if len(parts)==2 and all(Path(part).name==part and part not in ('','.','..') for part in parts):
            candidate=asset(sound_id,dict(run=parts[0],file=parts[1]))
            if candidate.is_file() and digest(candidate)==manifest['source_sha256']:
                return candidate
        for key,data in service.manifests(sound_id).items():
            for item in data['layers']:
                candidate=asset(sound_id,dict(run=key,file=item['file']))
                if item.get('sha256')==manifest['source_sha256'] and candidate.is_file() and digest(candidate)==manifest['source_sha256']:
                    return candidate
        raise HTTPException(404,'The exact search input is no longer available.')
    file=choice+'.wav'
    candidate=asset(sound_id,dict(run=run,file=file))
    layer=next((l for l in manifest['layers'] if l['file']==file),None)
    if not layer or not candidate.is_file() or layer.get('sha256') and digest(candidate)!=layer['sha256']:
        raise HTTPException(404,'The exact search audio is unavailable.')
    return candidate


def overlapping_refs(service,sound_id,state,source_hash):
    """Follow cached residual splits through their immutable source checksums."""
    current=state['composition']
    manifests=service.manifests(sound_id)
    previous=state.get('reviews',{})

    # Include retired SAM outputs, as an active residual may be several searches downstream.
    parents={}
    for run,data in manifests.items():
        if data['model'].startswith('sam-audio'):
            for layer in data['layers']:
                parent=data['source_sha256']
                sample_hash=layer.get('sha256') or digest(asset(sound_id,dict(run=run,file=layer['file'])))
                if sample_hash!=parent:
                    parents[sample_hash]=parent

    def follows_input(ref):
        review=ref.get('manual_review') or {}
        if review.get('provider_request'):
            return False
        if source_hash==state['source_sha256']:
            return True
        known=review.get('source_sha256')
        actual=asset(sound_id,ref)
        visited=set()
        for initial in (known,digest(actual) if actual.is_file() else None):
            key=initial
            while key and key not in visited:
                if key==source_hash:
                    return True
                visited.add(key)
                key=parents.get(key)
        return False

    overlaps=[ref for ref in current if follows_input(ref)]
    if overlaps:
        # Keep both parts of any existing reviewed split together for a reversible edit.
        groups={ref['run'] for ref in overlaps if ref['run'] in previous}
        return [ref for ref in current if ref in overlaps or ref['run'] in groups]
    return [ref for ref in current if not (ref.get('manual_review') or {}).get('provider_request')]


def matching_layer(service,sound_id,source,target,quality):
    if not quality or quality.get('failure_code')=='empty_target' or quality.get('reason')=='Negligible target energy':
        return None
    layers=[layer for layer in service.catalog(sound_id,show_all=False)['layers']
            if layer['usable'] and not layer.get('residual') and not layer.get('custom') and not layer.get('manual_review')]
    siblings={}
    for layer in layers:
        run,file=layer['audio_url'].split('/')[-2:]
        siblings[layer['id']]=str(asset(sound_id,dict(run=run,file=file)))
    if not siblings:
        return None
    scores=measure(dict(source=str(source),candidate=str(target),siblings=siblings,independent=True))['other_correlations']
    best=max(layers,key=lambda layer:scores[layer['id']])
    score=scores[best['id']]
    if score>=.92:
        return dict(id=best['id'],name=best['name'],correlation=round(score,3))
    return None


def attach(api,service):
    @api.get('/api/references/{sound_id}/search-audio/{run}/{choice}')
    def audio(sound_id:str,run:str,choice:Choice):
        data=find_attempt(service,sound_id,run)
        path=files_for(service,sound_id,run,choice,*data)
        return FileResponse(path,media_type='audio/wav')

    @api.post('/api/references/{sound_id}/search-audio/{run}/{choice}')
    def add(sound_id:str,run:str,choice:Choice):
        with MODEL_LOCK:
            state,attempt,manifest=find_attempt(service,sound_id,run)
            path=files_for(service,sound_id,run,choice,state,attempt,manifest)
            quality=manifest.get('quality') or attempt.get('quality') or {}
            if choice=='target' and (quality.get('failure_code')=='empty_target'
                                     or quality.get('reason')=='Negligible target energy'):
                raise HTTPException(422,'The estimated target is too quiet to add as a layer.')
            checksum=digest(path)
            current=state['composition']
            selections=state.setdefault('search_selections',{})
            selection=run+'/'+choice
            try:
                clip=measure({'clip':str(path)})
            except HTTPException:
                raise HTTPException(422,'This search audio is missing, silent, or has no playable duration.') from None
            if not clip.get('duration') or clip['duration']<1:
                raise HTTPException(422,'This search audio has no playable duration.')
            if checksum!=digest(path):
                raise HTTPException(409,'The audio changed before it could be added. Try again.')
            catalog=service.catalog(sound_id)
            active={layer['audio_url'] for layer in catalog['layers'] if layer['usable']}
            for ref in current:
                existing=asset(sound_id,ref)
                address=f'/api/references/{sound_id}/layers/{ref["run"]}/{ref["file"]}'
                if address in active and existing.is_file() and digest(existing)==checksum:
                    selections[selection]=dict(run=ref['run'],file=ref['file'])
                    service.save(sound_id,state)
                    return service.catalog(sound_id)
            if choice=='target':
                input_audio=files_for(service,sound_id,run,'input',state,attempt,manifest)
                match=matching_layer(service,sound_id,input_audio,path,quality)
                if match:
                    raise HTTPException(422,f'The estimated target closely matches the existing {match["name"]} layer.')
            replaced=overlapping_refs(service,sound_id,state,manifest['source_sha256'])
            review_id='search_'+uuid.uuid4().hex
            folder=storage.STORE/sound_id/review_id
            staging=folder.with_name('.'+folder.name)
            staged_file='exact.wav'
            staging.mkdir()
            try:
                shutil.copyfile(path,staging/staged_file)
                if digest(staging/staged_file)!=checksum:
                    raise HTTPException(409,'The audio changed while it was being added. Try again.')
                name=f'{attempt.get("instrument","Instrument").capitalize()} search · {LABELS[choice]}'
                names={identity(ref):next((l['name'] for l in catalog['layers'] if l['audio_url']==
                       f'/api/references/{sound_id}/layers/{ref["run"]}/{ref["file"]}'),ref['file']) for ref in replaced}
                replaced_ids=[l['id'] for ref in replaced for l in catalog['layers'] if
                              l['audio_url']==f'/api/references/{sound_id}/layers/{ref["run"]}/{ref["file"]}']
                kind='SAM remainder · mixed background audio' if choice=='residual' else 'SAM search audio · may contain bleed'
                provenance=dict(kind=kind,sam_run=run,candidate=choice,
                                original_decision=quality,source_sha256=manifest['source_sha256'],candidate_sha256=checksum,
                                replaced_layer_ids=replaced_ids,replaced_names=list(names.values()),method='exact file, source replacement')
                ref=dict(run=review_id,file=staged_file,name=name,automatic=True,manual_review=provenance)
                write_json(staging/'manifest.json',dict(source_sha256=state['source_sha256'],model='sam-search-selection',
                           operation='exact search audio',processing_seconds=0,quality=quality,review=provenance,
                           layers=[dict(clip,id='exact',file=staged_file,name=name,sha256=checksum,silent=False,
                                        custom=False,residual=False)]))
                staging.rename(folder)
            except Exception:
                if staging.exists():
                    shutil.rmtree(staging)
                raise
            first=next((i for i,old in enumerate(current) if old in replaced),len(current))
            state['composition']=[old for old in current if old not in replaced]
            state['composition'].insert(first,ref)
            state.setdefault('reviews',{})[review_id]=dict(previous_items=replaced,insert_at=first,replacements=[ref],provenance=provenance)
            selections[selection]=dict(run=review_id,file=staged_file)
            service.save(sound_id,state)
            return service.catalog(sound_id)

    @api.patch('/api/references/{sound_id}/layer-name/{layer_id}')
    def rename(sound_id:str,layer_id:str,request:LayerName):
        name=request.name.strip()
        if not name:
            raise HTTPException(422,'Enter a name for the layer.')
        with MODEL_LOCK:
            state=service.state(sound_id)
            layer=next((l for l in service.catalog(sound_id)['layers'] if l['id']==layer_id and l['usable']),None)
            if not state or not layer:
                raise HTTPException(404,'Unknown active layer.')
            run,file=layer['audio_url'].split('/')[-2:]
            current=next((r for r in state['composition'] if identity(r)==(run,file)),None)
            if current is None:
                raise HTTPException(404,'Unknown active layer.')
            current['name']=name
            service.save(sound_id,state)
            return service.catalog(sound_id)
