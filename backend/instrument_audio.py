"""Local measurements for Add Instrument only; never provider or model submission."""
import json
from pathlib import Path
import sys

import librosa
import numpy as np
import soundfile as sf

from backend.review_audio import RATE, activity, phrase_guidance, read


def guidance(path, voice=False):
    audio = read(path)
    result = dict(**activity(audio), phrases=phrase_guidance(audio),
                  tempo=None, key=None, melody=None, estimates_are_uncertain=True)
    mono = librosa.resample(audio.mean(axis=1), orig_sr=RATE, target_sr=11025)
    if voice:
        # A short monophonic voice can support a contour, never a reliable key/BPM claim.
        if len(mono) <= 30 * 11025:
            f0, voiced, probability = librosa.pyin(mono, sr=11025, fmin=65, fmax=1000,
                frame_length=1024, hop_length=256, n_thresholds=32)
            reliable = voiced & (probability >= .8) & np.isfinite(f0)
            contour = []
            times = librosa.frames_to_time(np.arange(len(f0)), sr=11025, hop_length=256)
            for start, end in result['phrases']:
                interval = (times >= start) & (times <= end)
                good = interval & reliable
                if np.count_nonzero(good) >= 5 and np.mean(reliable[interval]) >= .4:
                    notes = librosa.hz_to_midi(f0[good])
                    contour.append(dict(start=start, end=end, median_midi=round(float(np.median(notes)), 1),
                        contour='rising' if notes[-1]-notes[0]>2 else 'falling' if notes[-1]-notes[0]<-2 else 'roughly level'))
            result['melody'] = contour or None
        return result
    onset = librosa.onset.onset_strength(y=mono, sr=11025)
    bpm, beats = librosa.beat.beat_track(onset_envelope=onset, sr=11025)
    halves = [float(np.asarray(librosa.beat.beat_track(onset_envelope=part,sr=11025)[0]).item())
              for part in np.array_split(onset, 2)]
    tempo = float(np.asarray(bpm).item())
    if len(beats) >= 6 and 40 <= tempo <= 240 and all(abs(v-tempo)/tempo < .12 for v in halves):
        result['tempo'] = dict(bpm=round(tempo, 1), half_estimates=halves, confidence='consistent estimated pulse; meter unknown')
    chroma = librosa.feature.chroma_stft(y=mono, sr=11025).mean(axis=1)
    profiles = [[6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88],
                [6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17]]
    scores = sorted([(float(np.corrcoef(chroma,np.roll(p,k))[0,1]),k,m)
                     for m,p in enumerate(profiles) for k in range(12)], reverse=True)
    score, key, mode = scores[0]
    if np.isfinite(score) and score >= .8 and score-scores[1][0] >= .08:
        result['key'] = dict(label=librosa.midi_to_note(60+key, octave=False)+' '+['major','minor'][mode],
                             score=score, margin=score-scores[1][0], confidence='tentative tonal estimate')
    return result


def assemble(paths, destination, duration=None):
    parts = [read(path) for path in paths]
    if not parts or len({len(part) for part in parts}) != 1:
        raise ValueError('Extracted parts do not share one timeline.')
    signal = np.sum(parts, axis=0)
    raw_duration=len(signal)/RATE
    if duration is not None:
        signal=signal[:round(duration*RATE)]  # Crop only excess; never pad a short result to disguise it.
    if not np.isfinite(signal).all() or np.max(np.abs(signal)) > 1:
        raise ValueError('Extracted candidate is invalid or clips.')
    if Path(destination).exists():
        if not np.array_equal(read(destination),signal):
            raise ValueError('An immutable candidate already exists with different audio.')
    else:
        sf.write(destination, signal, RATE, subtype='FLOAT')
    return dict(**activity(signal), phrases=phrase_guidance(signal),trimmed_seconds=round(raw_duration-len(signal)/RATE,4))


if __name__ == '__main__':
    request = json.load(sys.stdin)
    result = (guidance(request['source'], request.get('voice', False)) if 'source' in request
              else assemble(request['parts'], request['destination'],request.get('duration')))
    print(json.dumps(result, allow_nan=False))
