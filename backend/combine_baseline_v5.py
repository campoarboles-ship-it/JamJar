"""Local analysis and conservative transformation. No model or provider calls."""
import json, sys, time, subprocess, hashlib
from pathlib import Path
import numpy as np
import librosa
import soundfile as sf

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
    parts=job['components']; t=time.perf_counter()
    info=[]
    for p in parts:
        harmony=analysis(p['path']); timing=analysis(p['source_path'])
        info.append(dict(harmony,bpm=timing['bpm'],beat=timing['beat'],tempo_seconds=timing['tempo_seconds']))
    timings['analysis_seconds']=time.perf_counter()-t
    timings['tempo_analysis_seconds']=sum(x['tempo_seconds'] for x in info)
    timings['harmonic_analysis_seconds']=sum(x['harmonic_seconds'] for x in info)
    rhythmic=lambda p: p['name'].lower() in ('drums','percussion')
    anchor=next((i for i,p in enumerate(parts) if p['name'].lower()=='drums'),0)
    harmonic=next((i for i,p in enumerate(parts) if not rhythmic(p)),0)
    stretch_bound,pitch_bound={'close':(.05,0),'balanced':(.15,2),'creative':(.25,4)}[job['mode']]
    signals=[]; transforms=[]; t=time.perf_counter()
    for i,p in enumerate(parts):
        x,rate=sf.read(p['path'],always_2d=True)
        if rate!=sr: x=librosa.resample(x.T,orig_sr=rate,target_sr=sr).T
        if x.shape[1]==1: x=np.repeat(x,2,axis=1)
        x=x[:,:2]; a=info[i]; base=info[anchor]
        ratio=1.
        if a['bpm']>0 and base['bpm']>0:
            ratio=min([base['bpm']/(a['bpm']*v) for v in (.5,1,2)],key=lambda r:abs(np.log(r)))
            if abs(ratio-1)>stretch_bound:
                warnings.append(p['name']+': rhythm difference exceeds adaptation limit; tempo preserved.'); ratio=1.
        shift=0
        if not rhythmic(p) and i!=harmonic:
            if min(a['key_confidence'],info[harmonic]['key_confidence'])>=.6:
                shift=(info[harmonic]['key']-a['key']+6)%12-6
                if abs(shift)>pitch_bound:
                    warnings.append(p['name']+': harmonic difference exceeds adaptation limit; pitch preserved.'); shift=0
            else: warnings.append(p['name']+': uncertain harmony; pitch preserved.')
        if abs(ratio-1)>.005: x=librosa.effects.time_stretch(x.T,rate=ratio).T
        if shift: x=librosa.effects.pitch_shift(x.T,sr=sr,n_steps=shift).T
        crop=a['beat']/ratio if a['beat'] is not None else 0
        x=x[round(crop*sr):]
        rms=float(np.sqrt(np.mean(x*x))); gain=min(2.,.10/max(rms,1e-8)); x*=gain
        signals.append(x); transforms.append(dict(**p,analysis=a,tempo_ratio=ratio,semitones=shift,crop_seconds=crop,gain=gain))
    timings['alignment_seconds']=time.perf_counter()-t; t=time.perf_counter()
    length=min(map(len,signals))
    if length<sr*3: raise ValueError('Not enough common audio after alignment')
    mix=sum(x[:length] for x in signals)
    scale=min(1.,.95/max(float(np.max(np.abs(mix))),1e-8)); mix*=scale
    fade=min(441,length//2); envelope=np.ones(length); envelope[:fade]=np.linspace(0,1,fade); envelope[-fade:]=np.linspace(1,0,fade)
    mix*=envelope[:,None]
    sf.write(folder/'mix.wav',mix,sr,subtype='PCM_16')
    # Retain aligned ingredients for immediate, exact Music Layers on this creation.
    for i,x in enumerate(signals): sf.write(folder/f'part_{i}.wav',x[:length]*scale*envelope[:,None],sr,subtype='FLOAT')
    timings['rendering_seconds']=time.perf_counter()-t; timings['total_seconds']=time.perf_counter()-start
    result=dict(components=transforms,parents=job['parents'],mode=job['mode'],timings=timings,warnings=warnings,
                duration=length/sr,sample_rate=sr,channels=2,peak=float(np.max(np.abs(mix))),mix_gain=scale,
                timing_anchor=parts[anchor]['sound_id'],harmonic_anchor=parts[harmonic]['sound_id'],processing_version='combine-2')
    (folder/'result.json').write_text(json.dumps(result,indent=2))

if __name__=='__main__':
    folder=Path(sys.argv[1]); run(json.loads((folder/'job.json').read_text()),folder)
