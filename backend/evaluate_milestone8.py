"""Render comparisons from immutable M7 inputs and analyze cached generations offline."""
import hashlib
import json
from html import escape
from pathlib import Path
from backend.combine_runner import run
from backend.combine_baseline_v6 import run as prior_runner
from backend.evaluate_milestone7 import component, metrics

ROOT = Path(__file__).resolve().parents[1]

def main():
    previous=ROOT/'data/milestone7/report.json'
    output=ROOT/'data/milestone8'
    output.mkdir(exist_ok=True)
    baseline=json.loads(previous.read_text())
    jazz_parts=[component('generated_2c59596f339d','piano'),component('generated_2e63877f7592','bass')]
    jazz_before=output/'jazz_piano_bass_previous'
    jazz_before.mkdir(exist_ok=True)
    if not (jazz_before/'result.json').exists():
        prior_runner(dict(components=jazz_parts,parents=[p['sound_id'] for p in jazz_parts],mode='balanced'),jazz_before)
    baseline['cases']['jazz_piano_bass']={'after':dict(result=json.loads((jazz_before/'result.json').read_text()),
                                                      audio=str(jazz_before/'mix.wav'),metrics=metrics(jazz_before))}
    for part in jazz_parts:
        for field in ('path','source_path'):
            baseline['unchanged_source_hashes'].setdefault(part[field],hashlib.sha256(Path(part[field]).read_bytes()).hexdigest())
    comparisons={}
    cards=[]
    for name,comparison in baseline['cases'].items():
        before=comparison['after']
        cases=[(name,{},None)]
        if name=='rock_guitar_drums':
            cases.append(('rock_explicit_repeat',{'extend_loop':True,'region_seconds':4},.35))
        for label,recipe,delay in cases:
            prior=before['result']
            parts=[{k:row[k] for k in ('sound_id','name','layer_id','path','source_path','parent_title')}
                   for row in prior['components']]
            if delay is not None:parts[-1]['delay_seconds']=delay
            folder=output/label
            folder.mkdir(exist_ok=True)
            result_file=folder/'result.json'
            if not result_file.exists():
                run(dict(components=parts,parents=prior['parents'],mode='balanced',recipe=recipe),folder)
            after=json.loads(result_file.read_text())
            comparisons[label]=dict(before=before,after=after,metrics=metrics(folder))
            src=Path(before['audio']).relative_to(ROOT/'data')
            earlier='M6 baseline' if label=='jazz_piano_bass' else 'M7'
            cards.append(f'<section><h2>{escape(label.replace("_"," "))}</h2><p>{earlier} · {prior["duration"]:.2f} s</p><audio controls src="../{src.as_posix()}"></audio><p>M8 · {after["duration"]:.2f} s</p><audio controls src="{label}/mix.wav"></audio><p>{escape(" ".join(after["warnings"]))}</p></section>')
    for path,expected in baseline['unchanged_source_hashes'].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==expected
    (output/'report.json').write_text(json.dumps(comparisons,indent=2))
    (output/'listen.html').write_text('<!doctype html><meta charset="utf-8"><title>JamJar M8 A/B</title><style>body{font:17px system-ui;max-width:850px;margin:40px auto;color:#531435;background:#fff9fb}section{border-bottom:1px solid #d9b7cc;padding:16px}</style><h1>JamJar Milestone 8 listening set</h1><p>Compare duration, attacks, bleed, and musical joins. The explicit repeat is a control demonstration with a chosen offset. Listening verdicts are open.</p>'+''.join(cards)+'<script>document.addEventListener("play",e=>document.querySelectorAll("audio").forEach(a=>{if(a!==e.target)a.pause()}),true)</script>')
    for name,comparison in comparisons.items():
        a=comparison['after']
        print(name,round(comparison['before']['result']['duration'],3),round(a['duration'],3),
              round(comparison['before']['result']['timings']['total_seconds'],3),round(a['timings']['total_seconds'],3),
              round(comparison['metrics']['peak'],3), [p['loop_count'] for p in a['components']])

if __name__=='__main__': main()
