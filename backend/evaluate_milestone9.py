"""Re-render the M8 cached cases and compare them without calling a model."""
import hashlib
import json
from html import escape
from pathlib import Path

import soundfile as sf
import numpy as np
from backend.combine_runner import run

ROOT=Path(__file__).resolve().parents[1]

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def seam_metrics(path, period, delay):
    samples,rate=sf.read(path)
    times=period*np.arange(1,4)+delay
    values=[]
    for at in times:
        frame=round(at*rate)
        window=samples[max(0,frame-round(.03*rate)):frame+round(.03*rate)]
        values.append(round(float(np.max(np.abs(np.diff(window,axis=0)))),5))
    return dict(join_seconds=times.tolist(),peak_sample_steps=values)

def main():
    previous=json.loads((ROOT/'data/milestone8/report.json').read_text())
    output=ROOT/'data/milestone9';output.mkdir(exist_ok=True)
    report={};cards=[];protected={}
    for case,baseline in previous.items():
        before=baseline['after']
        folder=output/case;folder.mkdir(exist_ok=True)
        parts=[{k:v for k,v in part.items() if k in ('sound_id','name','layer_id','path','source_path','parent_title','delay_seconds','desync')} for part in before['components']]
        for part in parts:
            for field in ('path','source_path'):
                protected.setdefault(part[field],digest(part[field]))
        old=ROOT/'data/milestone8'/case
        protected[str(old/'mix.wav')]=digest(old/'mix.wav')
        recipe=before['recipe']
        run(dict(components=parts,parents=before['parents'],mode=before['mode'],recipe=recipe),folder)
        after=json.loads((folder/'result.json').read_text())
        old_audio,_=sf.read(old/'mix.wav');new_audio,_=sf.read(folder/'mix.wav')
        entry=dict(before_seconds=before['duration'],after_seconds=after['duration'],
                   previous_render_seconds=before['timings']['total_seconds'],render_seconds=after['timings']['total_seconds'],
                   identical_samples=np.array_equal(old_audio,new_audio),peak=float(np.max(np.abs(new_audio))),
                   rms=float(np.sqrt(np.mean(new_audio*new_audio))),recipe=after)
        if case=='rock_explicit_repeat':
            for index,part in enumerate(before['components']):
                delay=part.get('delay_seconds',0)
                region=part['loop_region_seconds']
                entry.setdefault('seams',{})[part['name']]={
                    'before':seam_metrics(old/f'part_{index}.wav',region-part['crossfade_seconds'],delay),
                    'after':seam_metrics(folder/f'part_{index}.wav',region,delay),
                }
        report[case]=entry
        cards.append(f'<section><h2>{escape(case.replace("_"," "))}</h2><p>{"Same PCM samples" if entry["identical_samples"] else "Changed PCM samples"} · {after["duration"]:.2f} seconds</p><label>M8<audio controls src="../milestone8/{case}/mix.wav"></audio></label><label>M9<audio controls src="{case}/mix.wav"></audio></label><p>{escape(" ".join(after["warnings"]))}</p></section>')
        print(case,entry['identical_samples'],round(after['duration'],3),round(entry['peak'],3),round(entry['render_seconds'],3))
    assert all(digest(path)==expected for path,expected in protected.items())
    (output/'report.json').write_text(json.dumps(dict(cases=report,verified_sha256=protected),indent=2))
    (output/'listen.html').write_text('<!doctype html><meta charset="utf-8"><title>JamJar M9 listening comparisons</title>'
        '<style>body{font:17px system-ui;padding:24px;margin:auto;max-width:880px;color:#521439;background:#fff9fc}section{border-bottom:1px solid #d4b6c9;padding:18px 0}audio{display:block;margin:8px 0}</style>'
        '<h1>Milestone 9 listening comparisons</h1><p>Compare the joins, drum attacks and musical fit. Listening verdicts remain open.</p>'
        +''.join(cards)+'<script>document.addEventListener("play",event=>document.querySelectorAll("audio").forEach(audio=>{if(audio!==event.target)audio.pause()}),true)</script>')

if __name__=='__main__':main()
