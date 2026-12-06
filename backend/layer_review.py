"""Explicit review decisions share the layer catalog and preserve all prior assets."""
import json
import subprocess
import uuid

from fastapi import HTTPException
from pydantic import BaseModel, Field

from backend.layers import MODEL_LOCK, ROOT, digest, write_json
import backend.layers as storage


class Review(BaseModel):
    candidate: str = 'target'
    confirmed: bool = False
    revision: str = ''
    name: str = Field(default='',max_length=120)


def measure(payload):
    try:
        result=subprocess.run([str(ROOT/'backend/.combine-venv/bin/python'),str(ROOT/'backend/review_audio.py')],
                              input=json.dumps(payload),text=True,capture_output=True,check=True,timeout=60)
        return json.loads(result.stdout)
    except (OSError,ValueError,subprocess.SubprocessError):
        raise HTTPException(422,'The audio could not be measured for a safe layer edit.') from None


def asset(sound_id, ref):
    return storage.STORE/sound_id/ref['run']/ref['file']


def url(sound_id, ref):
    return f'/api/references/{sound_id}/layers/{ref["run"]}/{ref["file"]}'


def catalog_tracks(service, sound_id):
    return [dict(id=l['id'],label=l['name'],audio_url=l['audio_url']) for l in service.catalog(sound_id,False)['layers']
            if l.get('audio_url') and l['usable']]


def publish(service,sound_id,state,review_id,name,quality,report,source_ref,provenance):
    folder=storage.STORE/sound_id/review_id
    refs=[dict(run=review_id,file='target.wav',name=name,automatic=True,manual_review=provenance)]
    if source_ref:
        refs.append(dict(run=review_id,file='residual.wav',name=source_ref.get('name') or
                         ('Background / Other' if source_ref.get('background') else 'Remaining '+source_ref['file'].removesuffix('.wav')),
                         background=bool(source_ref.get('background')),automatic=True,manual_review=provenance))
    manifest=dict(source_sha256=state['source_sha256'],model='manual-layer-review',processing_seconds=0,
                  operation='manual layer review',layers=report['layers'],quality=quality,review=provenance)
    staging=folder.with_name('.'+folder.name)
    write_json(staging/'manifest.json',manifest)
    staging.rename(folder)
    state['composition']=[ref for ref in state['composition'] if ref!=source_ref]+refs
    state.setdefault('reviews',{})[review_id]=dict(previous=source_ref,replacements=refs,provenance=provenance)
    service.save(sound_id,state)
    return service.catalog(sound_id)


def attach(api,service):
    def evaluate(sound_id,run,choice,output=None,name=''):
        if choice not in ('target','residual'):
            raise HTTPException(422,'Choose the target or the returned residual.')
        manifest=service.manifests(sound_id).get(run)
        if not manifest or not manifest['model'].startswith('sam-audio'):
            raise HTTPException(404,'Unknown SAM audition.')
        state=service.state(sound_id)
        composition=(state or {}).get('composition',[])
        candidate=dict(run=run,file=choice+'.wav')
        root=service.source(sound_id)
        refs=[ref for ref in composition if asset(sound_id,ref).is_file()]
        current=next((ref for ref in refs if digest(asset(sound_id,ref))==manifest['source_sha256']),None)
        attempts=(state or {}).get('attempts',[])+(state or {}).get('manual_attempts',[])
        attempt=next((item for item in attempts if item.get('run')==run),{})
        tracks=[dict(id='original',label='Original soundtrack',audio_url=f'/api/sounds/{sound_id}/audio'),
                dict(id='target',label='Estimated target',audio_url=url(sound_id,dict(run=run,file='target.wav'))),
                dict(id='residual',label='Returned residual (may be mixed)',audio_url=url(sound_id,dict(run=run,file='residual.wav')))]
        input_url=attempt.get('input_url')
        if not input_url:
            if current:
                input_url=url(sound_id,current)
            elif attempt.get('input_asset'):
                parts=attempt['input_asset'].split('/')
                input_url=url(sound_id,dict(run=parts[-2],file=parts[-1]))
            elif manifest['source_sha256']==digest(root):
                input_url=tracks[0]['audio_url']
        if input_url:
            tracks.append(dict(id='input',label='Search input (may be mixed)',audio_url=input_url))
        tracks += catalog_tracks(service,sound_id)
        quality=manifest.get('quality') or attempt.get('quality') or {}
        result=dict(tracks=tracks,revision=service.catalog(sound_id)['revision'],quality=quality)
        active=(state or {}).get('reviews',{})
        existing=next((key for key,value in active.items() if value['provenance'].get('sam_run')==run),None)
        if existing:
            result.update(block='This search has a reviewed replacement.',review_id=existing)
        elif any(ref['run']==run and ref['file']==candidate['file'] for ref in composition):
            result['block']='This audio is already in the shared layer catalog.'
        elif not current:
            result['block']='The searched audio is the original mix or an older component. Review it on the timeline as an audition.'
        elif any(ref['run']==current['run'] for r in active.values() for ref in r['replacements']):
            result['block']='Undo the prior review of this component before replacing it.'
        else:
            evidence=measure(dict(source=str(asset(sound_id,current)),candidate=str(asset(sound_id,candidate)),
                                  siblings={ref['run']+'_'+ref['file']:str(asset(sound_id,ref))
                                            for ref in refs if ref!=current},output=str(output) if output else None,name=name))
            result.update(evidence)
        return result,state,current,manifest,candidate

    @api.get('/api/references/{sound_id}/layer-review/{run}')
    def preview(sound_id:str,run:str,candidate:str='target'):
        return evaluate(sound_id,run,candidate)[0]

    @api.post('/api/references/{sound_id}/layer-review/{run}')
    def accept(sound_id:str,run:str,request:Review):
        if not request.confirmed or not request.name.strip():
            raise HTTPException(422,'Listen first and confirm a name for the experimental layer.')
        with MODEL_LOCK:
            if service.catalog(sound_id)['revision']!=request.revision:
                raise HTTPException(409,'The catalog changed. Reopen the review.')
            review_id='review_'+uuid.uuid4().hex
            output=storage.STORE/sound_id/('.'+review_id)
            result,state,source,manifest,candidate=evaluate(sound_id,run,request.candidate,output,request.name.strip())
            if result.get('block'):
                raise HTTPException(409,result['block'])
            provenance=dict(kind='experimental / may contain bleed',sam_run=run,candidate=request.candidate,
                            original_decision=result['quality'],source_sha256=manifest['source_sha256'],
                            root_sha256=state['source_sha256'],replaced_layer_id=source['run']+'_'+source['file'].removesuffix('.wav'),candidate_sha256=digest(asset(sound_id,candidate)),
                            siblings_checked=result['other_correlations'],method='same-timeline subtraction')
            return publish(service,sound_id,state,review_id,request.name.strip(),result['quality'],result,source,provenance)

    @api.delete('/api/references/{sound_id}/layer-review/{review_id}')
    def undo(sound_id:str,review_id:str):
        with MODEL_LOCK:
            state=service.state(sound_id)
            reviews=(state or {}).get('reviews',{})
            record=reviews.get(review_id)
            if not record:
                raise HTTPException(404,'Unknown reviewed layer.')
            ids={(ref['run'],ref['file']) for ref in record['replacements']}
            active={(ref['run'],ref['file']) for ref in state['composition']}
            if not ids<=active:
                raise HTTPException(409,'A later layer edit uses this replacement. Undo that edit first.')
            state['composition']=[ref for ref in state['composition'] if (ref['run'],ref['file']) not in ids]
            if 'previous_items' in record:
                at=record['insert_at']
                state['composition'][at:at]=record['previous_items']
            elif record.get('previous'):
                state['composition'].append(record['previous'])
            del reviews[review_id]
            service.save(sound_id,state)
            return service.catalog(sound_id)
