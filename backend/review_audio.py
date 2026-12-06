"""Measurements and immutable stereo assets for layer review, in the audio environment."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import soundfile as sf

RATE = 44100


def read(path):
    raw = subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',path,'-vn',
                                   '-ar',str(RATE),'-ac','2','-f','f32le','-'],timeout=25)
    signal = np.frombuffer(raw,dtype='<f4').reshape(-1,2)
    if not len(signal) or not np.isfinite(signal).all():
        raise ValueError('Invalid or empty audio')
    return signal


def rms(signal):
    return float(np.sqrt(np.mean(np.square(signal),dtype=np.float64)))


def correlation(a, b):
    n = min(len(a),len(b))
    a,b = a[:n:4].mean(axis=1),b[:n:4].mean(axis=1)
    normal = max(float(np.linalg.norm(a)*np.linalg.norm(b)),1e-10)
    return abs(float(np.dot(a,b))/normal)


def layer(path, signal, name, *, residual=False):
    sf.write(path,signal,RATE,subtype='FLOAT')
    return dict(id=path.stem,name=name,file=path.name,duration=len(signal)/RATE,
                sample_rate=RATE,channels=2,silent=rms(signal)<.0003,residual=residual,
                peaks=[float(np.max(np.abs(chunk))) for chunk in np.array_split(signal,80)],
                sha256=hashlib.sha256(path.read_bytes()).hexdigest())

def clip_info(path):
    info=sf.info(path)
    signal=read(path)
    if info.frames<=0 or rms(signal)<.0003:
        raise ValueError('Empty or effectively silent audio')
    return dict(duration=info.duration,sample_rate=info.samplerate,channels=info.channels,
                peaks=[float(np.max(np.abs(chunk),initial=0)) for chunk in np.array_split(signal,80)])


def sustained_frames(signal):
    hop = round(.02 * RATE)
    frames = signal[:len(signal) // hop * hop].reshape(-1, hop, 2)
    levels = np.sqrt(np.mean(frames ** 2, axis=(1, 2)))
    audible = levels >= max(.001, .08 * levels.max(initial=0))
    return np.flatnonzero(audible[:-1] & audible[1:])


def activity(signal):
    sustained = sustained_frames(signal)
    return dict(duration=len(signal) / RATE,
                onset_seconds=round(float(sustained[0]) * .02, 3) if sustained.size else None,
                last_activity_seconds=round(float(sustained[-1] + 2) * .02, 3) if sustained.size else None)


def phrase_guidance(signal):
    frames = sustained_frames(signal)
    if not frames.size:
        return []
    phrases = np.split(frames, np.flatnonzero(np.diff(frames) >= 23) + 1)
    return [[round(float(phrase[0]) * .02, 2), round(float(phrase[-1] + 2) * .02, 2)]
            for phrase in phrases if len(phrase) >= 6]


def accompaniment_fit(source, candidate, offset=0):
    first, end = source['onset_seconds'], source['last_activity_seconds']
    candidate_end = candidate['last_activity_seconds']
    if first is None or end is None or candidate_end is None:
        return None
    tolerance = max(.75, min(2., (end - first) * .15))
    shifted_end = min(source['duration'], candidate_end + offset)
    return dict(minimum_candidate_end=round(end-tolerance, 3),
                candidate_end_seconds=round(shifted_end,3),
                uncovered_ending_seconds=round(max(0.,end-shifted_end),3),
                partial=round(shifted_end,3)<round(end-tolerance,3))


def fit_candidate(candidate, frames, offset):
    shift = round(offset * RATE)
    shifted = np.pad(candidate, ((shift, 0), (0, 0))) if shift > 0 else candidate[-shift:]
    return np.pad(shifted[:frames], ((0, max(0, frames - len(shifted))), (0, 0)))


def audition(request):
    source, candidate = read(request['source']), read(request['candidate'])
    if 'render' in request:
        fitted = fit_candidate(candidate, len(source), request['offset'])
        mix = source * request['source_level'] + fitted * request['candidate_level']
        sf.write(request['render'], mix, RATE, subtype='FLOAT')
        return dict(duration=len(source) / RATE, peak=float(np.max(np.abs(mix))))
    timing = dict(source=activity(source), candidate=activity(candidate), suggested_offset=None)
    a, b = (timing[track]['onset_seconds'] for track in ('source', 'candidate'))
    if a is not None and b is not None and .03 <= abs(a - b) <= .75:
        timing['suggested_offset'] = round(a - b, 3)
    timing['fit'] = accompaniment_fit(timing['source'],timing['candidate'])
    return timing


def review(request):
    candidate=read(request['candidate'])
    source=read(request['source'])
    sibling_scores={name:correlation(candidate,read(path)) for name,path in request['siblings'].items()}
    source_score=correlation(candidate,source)
    report=dict(source_correlation=source_score,other_correlations=sibling_scores,candidate_rms=rms(candidate))
    max_overlap=max(sibling_scores.values(),default=0)
    if report['candidate_rms']<.001:
        return dict(report,block='The candidate is effectively silent.')
    if max_overlap>=.82:
        return dict(report,block='The candidate closely duplicates audio that would remain in another layer.')
    if request.get('independent'):
        if source_score>=.55:
            return dict(report,block='The candidate shares too much of the original waveform to add on top.')
        fit=accompaniment_fit(activity(source),activity(candidate),request.get('offset',0))
        report['fit']=fit
        if not request.get('output'):
            return report
        if fit and fit['partial'] and not request.get('allow_partial'):
            return dict(report,block='The candidate leaves the ending uncovered. Save it as a partial layer to keep the shorter section.')
        candidate=fit_candidate(candidate,len(source),request.get('offset',0))
        if rms(candidate)<.001:
            return dict(report,block='The offset moved the audible candidate outside the soundtrack.')
    else:
        if abs(len(candidate)-len(source))>round(.05*RATE):
            return dict(report,block='The candidate and searched component have different durations.')
        if not .25<=source_score<.96:
            reason=('The candidate closely duplicates the searched component.' if source_score>=.96
                    else 'The candidate is too weakly related to the searched component for a safe split.')
            return dict(report,block=reason)
        n=len(source)
        candidate=np.pad(candidate[:n],((0,max(0,n-len(candidate))),(0,0)))
        ratio=rms(candidate)/max(rms(source),1e-10)
        remainder=source-candidate
        if not .032<=ratio<=1 or rms(remainder)<.04*rms(source) or np.max(np.abs(remainder))>1:
            return dict(report,block='A useful, unclipped complement could not be made from this component.')
        report['recommended_mix_error']=rms(source-candidate-remainder)/max(rms(source),1e-10)
    if not request.get('output'):
        return report
    out=Path(request['output'])
    out.mkdir(exist_ok=False)
    name=request['name']
    if (report.get('fit') or {}).get('partial'):
        name+=' · partial'
    layers=[layer(out/'target.wav',candidate,name)]
    if not request.get('independent'):
        layers.append(layer(out/'residual.wav',remainder,'Remaining source',residual=True))
    return dict(report,layers=layers)


if __name__=='__main__':
    request=json.load(sys.stdin)
    if 'clip' in request:
        result=clip_info(request['clip'])
    elif 'guidance' in request:
        signal=read(request['guidance'])
        result=dict(**activity(signal),phrases=phrase_guidance(signal))
    elif request.get('audition'):
        result=audition(request)
    else:
        result=review(request)
    print(json.dumps(result))
