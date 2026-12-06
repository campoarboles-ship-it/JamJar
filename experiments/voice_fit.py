"""Measure a conditioned mix and estimate its added signal only if the source is retained."""
import json
from pathlib import Path
import sys

import numpy as np
from scipy.signal import correlate, correlation_lags
import soundfile as sf

from backend.review_audio import RATE, activity, fit_candidate, read, rms


def project_voice(source, transformed):
    source_mono=source.mean(1)
    transformed_mono=transformed.mean(1)
    correlations=correlate(transformed_mono,source_mono,method='fft')
    lags=correlation_lags(len(transformed_mono),len(source_mono))
    allowed=np.abs(lags)<=round(.75*RATE)
    lag=int(lags[allowed][np.argmax(correlations[allowed])])
    aligned=fit_candidate(source,len(transformed),lag/RATE)
    coefficients=np.sum(aligned*transformed,axis=0,dtype=float)/np.maximum(np.sum(aligned**2,axis=0,dtype=float),1e-10)
    estimate=aligned*coefficients
    consistency=[]
    for start in range(0,len(aligned),RATE//2):
        original=aligned[start:start+RATE//2]
        mixed=transformed[start:start+RATE//2]
        if rms(original)<max(.006,rms(aligned)*.25):
            continue
        consistency.append(float(np.sum(original*mixed)/(np.linalg.norm(original)*np.linalg.norm(mixed)+1e-10)))
    duration_delta=(len(transformed)-len(source))/RATE
    details=dict(lag_seconds=lag/RATE,duration_delta_seconds=duration_delta,
                 gain=coefficients.tolist(),active_voice_windows=len(consistency),
                 window_correlation_lower_quartile=float(np.quantile(consistency,.25)) if consistency else None)
    if duration_delta<-.15:
        return None,dict(**details,decision='The conditioned mix cuts off part of the source timeline.')
    if (len(consistency)<4 or details['window_correlation_lower_quartile']<.9
            or not np.all((coefficients>=.35)&(coefficients<=2))):
        return None,dict(**details,decision='Original voice was not retained closely enough for subtraction.')
    residual=transformed-estimate
    if rms(residual)<.003:
        return None,dict(**details,decision='There is no substantial added signal after subtraction.')
    return residual,dict(**details,decision='Possible accompaniment; listen for changed voice, bleed and artifacts.')


def analyze(source_path, text_path, destination):
    source=read(str(source_path))
    text=read(str(text_path))
    report=dict(source=activity(source),text_candidate=activity(text),model_runs=0)
    audition=source*.65+fit_candidate(text,len(source),0)*.5
    sf.write(destination/'text-only-with-source.wav',audition,RATE,subtype='FLOAT')
    mix_file=destination/'conditioned-full-mix.wav'
    if mix_file.is_file():
        transformed=read(str(mix_file))
        residual,decision=project_voice(source,transformed)
        report['conditioned']=dict(timing=activity(transformed),**decision)
        if residual is not None:
            candidate=fit_candidate(residual,len(source),-decision['lag_seconds'])
            report['derived_candidate']=activity(candidate)
            sf.write(destination/'conditioned-possible-accompaniment.wav',candidate,RATE,subtype='FLOAT')
            sf.write(destination/'conditioned-candidate-with-source.wav',source*.65+candidate*.5,RATE,subtype='FLOAT')
    (destination/'comparison.json').write_text(json.dumps(report,indent=2))
    return report


if __name__=='__main__':
    source,text,destination=map(Path,sys.argv[1:])
    print(json.dumps(analyze(source,text,destination),indent=2))
