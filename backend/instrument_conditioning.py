"""Source-conditioned instrument requests, with isolated auditions before publication."""
import json
import subprocess

from fastapi import HTTPException
from backend import layers
from backend.instruments import mentions
from backend.layer_review import asset, measure


def local_audio(payload):
    result = subprocess.run([str(layers.ROOT/'backend/.combine-venv/bin/python'),'-m','backend.instrument_audio'],
        cwd=layers.ROOT,input=json.dumps(payload),text=True,capture_output=True,timeout=90,check=True)
    return json.loads(result.stdout)


def source_guidance(source, voice):
    return local_audio(dict(source=str(source),voice=voice))


def instructions(guidance, voice):
    text = ['Follow the uploaded audio timing and musical phrases; create only the requested new instrumental part.',
            'Do not reproduce the source voice, backing track or existing instruments.']
    if guidance.get('onset_seconds') is not None:
        text.append(f"First sustained source attack at {guidance['onset_seconds']:.2f}s; follow its lead-in.")
    if guidance.get('last_activity_seconds') is not None:
        text.append(f"Cover the source through {guidance['last_activity_seconds']:.2f}s, including the final phrase.")
    if guidance.get('phrases'):
        spans=', '.join(f'{start:.2f}–{end:.2f}s' for start,end in guidance['phrases'][:16])
        text.append('Approximate audible phrases: '+spans+'. Respect the pauses between them.')
    if voice:
        text.append('Follow the voice melody and flexible phrase shape; no assumed metronomic tempo or key. No vocals in the output.')
        if guidance.get('melody'):
            text.append('Measured tentative contour: '+', '.join(f"{p['start']:.2f}–{p['end']:.2f}s {p['contour']}" for p in guidance['melody'])+'.')
    else:
        if guidance.get('tempo'):
            text.append(f"Tentative pulse {guidance['tempo']['bpm']} BPM; follow the uploaded groove over this estimate.")
        if guidance.get('key'):
            text.append('Tentative tonal center '+guidance['key']['label']+'; follow the actual source harmony.')
    return ' '.join(text)


def isolate(source, folder, job, source_service):
    """One Demucs pass; at most one SAM search, solely on its untouched Other stem."""
    transformed = folder/'preview.wav'
    private_id = 'instrument_'+job['id'].replace('-','')
    service = layers.LayerService(lambda _: transformed)
    report = dict(status='comparison_only', transformed_sha256=layers.digest(transformed), attempts=[],
                  detail='Only a transformed mix is available. No independent instrument has been accepted.')
    try:
        with layers.MODEL_LOCK:
            run, manifest, cached = service.run(private_id, transformed, 'demucs')
            report['attempts'].append(dict(model=manifest['model'],run=run,cached=cached,
                                           input_sha256=layers.digest(transformed)))
            stems = {part['id']:part for part in manifest['layers']}
            known = {'piano':'piano','guitar':'guitar','acoustic guitar':'guitar','electric guitar':'guitar',
                     'drums':'drums','bass':'bass'}
            for name in job['instruments']:
                matches={instrument for _,instrument,_ in mentions(name)}
                if len(matches)==1 and next(iter(matches)) in {'piano','guitar','bass','drums'}:
                    known[name]=next(iter(matches))
            requested = list(dict.fromkeys(known[name] for name in job['instruments'] if name in known))
            parts = [layers.STORE/private_id/run/stems[name]['file'] for name in requested
                     if name in stems and not stems[name].get('silent')]
            missing = [name for name in requested if name not in stems or stems[name].get('silent')]
            custom = [name for name in job['instruments'] if name not in known]
            if missing:
                report['detail']='The requested dedicated stem is negligible: '+', '.join(missing)+'.'
                return report
            if custom:
                other = layers.STORE/private_id/run/'other.wav'
                sam_run, sam_data, sam_cached = service.run(private_id, other, 'sam', ', '.join(custom), layers.SAM_MODEL)
                quality = service.quality(private_id, other, sam_run, sam_data)
                report['attempts'].append(dict(model=sam_data['model'],run=sam_run,cached=sam_cached,
                    input_sha256=layers.digest(other),input_asset=str(other.relative_to(layers.ROOT)),
                    prompt=', '.join(custom),settings=sam_data.get('settings'),quality=quality))
                if not quality.get('accepted'):
                    report['detail']='The custom extraction failed the existing SAM quality check. The transformed mix remains comparison-only.'
                    return report
                parts.append(layers.STORE/private_id/sam_run/'target.wav')
            if not parts:
                return report
            candidate = folder/'candidate.wav'
            report['candidate_timing'] = local_audio(dict(parts=[str(path) for path in parts],destination=str(candidate),duration=job['target_duration']))
            state = source_service.state(job['source_id'])
            refs = (state or {}).get('composition',[])
            siblings = {ref['run']+'_'+ref['file']:str(asset(job['source_id'],ref)) for ref in refs
                        if asset(job['source_id'],ref).is_file()}
            report['check'] = measure(dict(source=str(source),candidate=str(candidate),siblings=siblings,independent=True))
            report['candidate_sha256'] = layers.digest(candidate)
            report['parts'] = [dict(path=str(path.relative_to(layers.ROOT)),sha256=layers.digest(path)) for path in parts]
            source_timing = measure(dict(guidance=str(source)))
            report['source_timing'] = source_timing
            first, last = source_timing.get('onset_seconds'), report['candidate_timing'].get('onset_seconds')
            report['first_attack_delta_seconds'] = round(last-first,3) if first is not None and last is not None else None
            if first is None or last is None or abs(last-first)>2:
                report['check']['block']='The extracted instrument misses the source opening by more than the supported timing adjustment.'
            duration_delta = report['candidate_timing']['duration'] - job['target_duration']
            report['duration_delta_seconds'] = round(duration_delta,4)
            if abs(duration_delta) > .15:
                report['check']['block']='The transformed result does not cover the exact source timeline.'
            if (report['check'].get('fit') or {}).get('partial'):
                report['check']['block']='The extracted instrument stops before the meaningful source ending.'
            if report['check'].get('block'):
                report['detail']=report['check']['block']
            else:
                report.update(status='needs_listening',detail='Extracted candidate requires human listening for instrument identity, source bleed, phrase timing and full coverage.')
    except (HTTPException,OSError,ValueError,subprocess.SubprocessError):
        report['detail']='Isolation could not be completed. The provider mix and original are preserved; no generation was retried.'
    return report
