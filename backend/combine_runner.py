"""Local analysis and conservative transformation. No model or provider calls."""
import json, os, sys, time, subprocess, hashlib
from pathlib import Path
import numpy as np
import librosa
import soundfile as sf

def repeat_region(signal, frames, crossfade):
    """Repeat a selected region with complementary ramps and bounded output."""
    result=signal.copy()
    count=0
    while len(result)<frames:
        ramp=np.linspace(0,1,crossfade)[:,None]
        result[-crossfade:]=result[-crossfade:]*(1-ramp)+signal[:crossfade]*ramp
        result=np.concatenate((result,signal[crossfade:]))
        count+=1
    return result[:frames],count

def repeat_on_period(region, frames, crossfade, continuation=None, lead_in=None):
    """Crossfade using neighboring samples without shortening the loop period."""
    period = len(region)
    count = (frames-1)//period
    output = np.tile(region, (count+1, 1))[:frames].copy()
    ramp = np.linspace(0, 1, crossfade)[:, None]
    for seam in range(period, frames, period):
        if lead_in is not None:
            output[seam-crossfade:seam] = region[-crossfade:]*(1-ramp) + lead_in*ramp
        else:
            size = min(crossfade, frames-seam)
            output[seam:seam+size] = continuation[:size]*(1-ramp[:size]) + region[:size]*ramp[:size]
    return output, count

def run(job, folder):
    start=time.perf_counter(); sr=44100; timings={}; warnings=[]
    def analysis(path):
        key=hashlib.sha256(Path(path).read_bytes()).hexdigest()
        cache=folder.parent/'analysis'; cache.mkdir(exist_ok=True)
        saved=cache/(key+'.json')
        if saved.exists(): return json.loads(saved.read_text())
        y,_=librosa.load(path,sr=22050)
        t=time.perf_counter(); onset=librosa.onset.onset_strength(y=y,sr=22050)
        tempo,beats=librosa.beat.beat_track(onset_envelope=onset,sr=22050,units='time')
        tempo_time=time.perf_counter()-t; t=time.perf_counter()
        chroma=librosa.feature.chroma_stft(y=y,sr=22050).mean(axis=1)
        profiles=[np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88]),np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])]
        scores=sorted([(float(np.corrcoef(chroma,np.roll(p,k))[0,1]),k,m) for m,p in enumerate(profiles) for k in range(12)],reverse=True)
        score,key,mode=scores[0]
        result=dict(bpm=float(np.asarray(tempo).item()),beat=float(beats[0]) if len(beats)>=3 else None,
                    key=key,mode=['major','minor'][mode],key_confidence=score if np.isfinite(score) else 0,
                    key_label=['C','C#','D','Eb','E','F','F#','G','Ab','A','Bb','B'][key]+' '+['major','minor'][mode],
                    tempo_seconds=tempo_time,harmonic_seconds=time.perf_counter()-t)
        saved.write_text(json.dumps(result)); return result
    if job.get('inspect'):
        print(json.dumps(analysis(job['inspect']))); return
    recipe=job.get('recipe',{}); parts=job['components']; t=time.perf_counter()
    warnings.extend((job.get('compatibility') or {}).get('warnings',[]))
    info=[]
    for p in parts:
        timing=dict(analysis(p['source_path']))
        timing['bpm']=recipe.get('bpm',{}).get(p['sound_id'],timing['bpm'])*recipe.get('time_factors',{}).get(p['sound_id'],1)
        correction=recipe.get('keys',{}).get(p['sound_id'])
        if correction:timing.update(key=correction['tonic'],mode=correction['mode'],key_confidence=1.,user_corrected=True,key_label=['C','C#','D','Eb','E','F','F#','G','Ab','A','Bb','B'][correction['tonic']]+' '+correction['mode'])
        info.append(timing)
    timings['analysis_seconds']=time.perf_counter()-t
    timings['tempo_analysis_seconds']=sum(x['tempo_seconds'] for x in info)
    timings['harmonic_analysis_seconds']=sum(x['harmonic_seconds'] for x in info)
    rhythmic=lambda p: p['name'].lower() in ('drums','percussion')
    anchor=next((i for i,p in enumerate(parts) if p['name'].lower()=='drums'),0)
    harmonic=next((i for i,p in enumerate(parts) if not rhythmic(p)),0)
    anchor=next((i for i,p in enumerate(parts) if p['sound_id']==recipe.get('timing_anchor')),anchor)
    harmonic=next((i for i,p in enumerate(parts) if p['sound_id']==recipe.get('harmonic_anchor') and not rhythmic(p)),harmonic)
    warnings.append('Beat positions are estimates, not verified downbeats. Chord progressions and melodies may still conflict.')
    stretch_bound,pitch_bound={'close':(.05,0),'balanced':(.15,2),'creative':(.25,4)}[job['mode']]
    signals=[]; transforms=[]; t=time.perf_counter()
    for i,p in enumerate(parts):
        x,rate=sf.read(p['path'],always_2d=True)
        if rate!=sr: x=librosa.resample(x.T,orig_sr=rate,target_sr=sr).T
        if x.shape[1]==1: x=np.repeat(x,2,axis=1)
        x=x[:,:2]; a=info[i]; base=info[anchor]
        ratio=1.
        if a['bpm']>0 and base['bpm']>0 and (a.get('beat') is not None or p['sound_id'] in recipe.get('bpm',{})):
            equivalents=(1,) if p['sound_id'] in recipe.get('time_factors',{}) or parts[anchor]['sound_id'] in recipe.get('time_factors',{}) else (.5,1,2)
            ratio=min([base['bpm']/(a['bpm']*v) for v in equivalents],key=lambda r:abs(np.log(r)))
            if abs(ratio-1)>stretch_bound:
                warnings.append(p['name']+': rhythm difference exceeds adaptation limit; tempo preserved.'); ratio=1.
        shift=0
        if not recipe.get('preserve_pitch') and not rhythmic(p) and p['sound_id']!=parts[harmonic]['sound_id']:
            if a['mode']!=info[harmonic]['mode']:
                warnings.append(p['name']+': major/minor estimates differ; pitch preserved. A tonic shift cannot repair the chord progression.')
            elif min(a['key_confidence'],info[harmonic]['key_confidence'])>=.7:
                shift=(info[harmonic]['key']-a['key']+6)%12-6
                if abs(shift)>pitch_bound:
                    warnings.append(p['name']+': harmonic difference exceeds adaptation limit; pitch preserved.'); shift=0
            else: warnings.append(p['name']+': uncertain harmony; pitch preserved.')
        if abs(ratio-1)>.005:
            # FFmpeg's overlap-add tempo filter avoids the phase-vocoder route
            # for attack-heavy material. Listening is still required for artifacts.
            raw=subprocess.run(['ffmpeg','-v','error','-f','f32le','-ar',str(sr),'-ac','2','-i','pipe:0','-af',f'atempo={ratio}','-f','f32le','pipe:1'],input=x.astype('<f4').tobytes(),capture_output=True,check=True).stdout
            x=np.frombuffer(raw,dtype='<f4').reshape(-1,2).copy()
        if shift: x=librosa.effects.pitch_shift(x.T,sr=sr,n_steps=shift).T
        crop=(a['beat']/ratio if a['beat'] is not None else 0)+recipe.get('offsets',{}).get(p['sound_id'],0)
        x=x[round(crop*sr):] if crop>=0 else np.pad(x,((round(-crop*sr),0),(0,0)))
        # One gain per reference retains relative levels of its instruments.
        original,_=sf.read(p['source_path'],always_2d=True)
        rms=float(np.sqrt(np.mean(original*original))); gain=min(2.,.18/max(rms,1e-8)); x*=gain
        signals.append(x); transforms.append(dict(**p,analysis=a,tempo_ratio=ratio,semitones=shift,crop_seconds=crop,gain=gain))
    timings['alignment_seconds']=time.perf_counter()-t; t=time.perf_counter()
    region_start=round(recipe.get('region_start',0)*sr)
    common=min(map(len,signals))-region_start
    target_seconds=recipe.get('target_duration_seconds') or 15
    target=round(target_seconds*sr)
    explicit_region=recipe.get('region_seconds')
    requested=round((explicit_region or target_seconds)*sr)
    if recipe.get('extend_loop') and explicit_region is None and common<target:
        # Leave neighboring samples for the wrap without changing the requested render duration.
        requested=common-(round(.025*sr) if region_start<round(.025*sr) else 0)
    length=min(common,requested,target)
    if length<sr*.25: raise ValueError('Not enough common audio after alignment')
    loops=0;crossfade=0;region_length=length;join_side=None
    region_end=region_start+length
    regions=[x[region_start:region_end].copy() for x in signals]
    if recipe.get('extend_loop') and length<target:
        if length<requested:
            warnings.append('The chosen repeat region does not fit every layer. Move its start earlier or shorten it.')
        else:
            fade_frames=round(.025*sr)
            if region_start>=fade_frames:
                join_side='before boundary'
            elif common-length>=fade_frames:
                join_side='after boundary'
            if join_side:
                extended=[]
                for x,region in zip(signals,regions):
                    context=(dict(lead_in=x[region_start-fade_frames:region_start]) if join_side=='before boundary'
                             else dict(continuation=x[region_end:region_end+fade_frames]))
                    extended.append(repeat_on_period(region,target,fade_frames,**context))
                regions=[x for x,_ in extended];loops=extended[0][1];length=target
                crossfade=fade_frames
                warnings.append('Listen across the repeats. If drum hits double or the phrase breaks, move the region boundary or turn off repeating.')
            else:
                warnings.append('There is no room for a 25 ms crossfade around this region. Move the start later or shorten the region. This preview uses one pass.')
    elif common<target and requested>=target:
        warnings.append(f'One pass uses {length/sr:.2f} seconds of common audio. Choose a repeat region to reach {target_seconds:g} seconds.')
    if loops:
        excerpt_type='repeated_desync' if any(p.get('desync') or p.get('delay_seconds') for p in parts) else 'repeated'
    else:
        excerpt_type='trimmed' if region_start or region_length<common or any(p['crop_seconds'] or p.get('delay_seconds') for p in transforms) else 'natural'
    signals=regions
    for index,(signal,part) in enumerate(zip(signals,transforms)):
        delay=round(part.get('delay_seconds',0)*sr)
        if delay>0:signal=np.pad(signal,((delay,0),(0,0)))[:length]
        if delay<0:signal=np.pad(signal[-delay:],((0,-delay),(0,0)))[:length]
        if delay:
            ramp=min(round(.01*sr),length-abs(delay))
            if delay>0:signal[delay:delay+ramp]*=np.linspace(0,1,ramp)[:,None]
            else:signal[length+delay-ramp:length+delay]*=np.linspace(1,0,ramp)[:,None]
        signals[index]=signal
        part.update(loop_count=loops,loop_start_seconds=region_start/sr,loop_region_seconds=region_length/sr,
                    loop_period_seconds=region_length/sr if loops else None,
                    crossfade_seconds=crossfade/sr,crossfade_position=join_side)
    mix=sum(signals)
    scale=min(1.,.95/max(float(np.max(np.abs(mix))),1e-8)); mix*=scale
    fade=min(441,length//2); envelope=np.ones(length); envelope[:fade]=np.linspace(0,1,fade); envelope[-fade:]=np.linspace(1,0,fade)
    mix*=envelope[:,None]
    sf.write(folder/'mix.wav',mix,sr,subtype='PCM_16')
    # Retain aligned ingredients for immediate, exact Music Layers on this creation.
    for i,x in enumerate(signals): sf.write(folder/f'part_{i}.wav',x[:length]*scale*envelope[:,None],sr,subtype='FLOAT')
    timings['rendering_seconds']=time.perf_counter()-t; timings['total_seconds']=time.perf_counter()-start
    result=dict(components=transforms,parents=job['parents'],mode=job['mode'],timings=timings,warnings=warnings,
                duration=length/sr,sample_rate=sr,channels=2,peak=float(np.max(np.abs(mix))),mix_gain=scale,
                timing_anchor=parts[anchor]['sound_id'],harmonic_anchor=parts[harmonic]['sound_id'],recipe=recipe,compatibility=job.get('compatibility'),processing_version='combine-6',
                duration_target=target_seconds,excerpt_type=excerpt_type,
                region_start=region_start/sr,region_note='User-selected or common region. Phrase boundaries are unverified.')
    (folder/'result.json').write_text(json.dumps(result,indent=2))

if __name__=='__main__':
    if sys.argv[1]=='--inspect':
        default=Path(__file__).resolve().parents[1]/'data'
        inspection=Path(os.environ.get('JAMJAR_DATA_DIR',str(default)))/'combinations/inspection'
        inspection.parent.mkdir(parents=True,exist_ok=True)
        run({'inspect':sys.argv[2]},inspection)
    else:
        folder=Path(sys.argv[1]); run(json.loads((folder/'job.json').read_text()),folder)
