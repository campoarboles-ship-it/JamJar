"""Bounded, existing-stem comparisons; no model or network calls."""
import json,hashlib,time
from pathlib import Path
import numpy as np
import librosa
import soundfile as sf
from backend.combine_baseline_v6 import run as before
from backend.combine_runner import run as after
ROOT=Path(__file__).resolve().parents[1]
def component(id,name):
    rows=json.loads((ROOT/'data/generated_audio/index.json').read_text())
    row=next(x for x in rows if x['id']==id) if id!='jazz' else {'path':'experiments/open_vocab/input/generated_jazz_trio.wav','title':'Jazz fixture'}
    for manifest in (ROOT/'data/separated'/id).glob('*/manifest.json'):
        data=json.loads(manifest.read_text())
        if data['model']!='htdemucs_6s':continue
        layer=next((x for x in data['layers'] if x['id']==name),None)
        if layer:return dict(sound_id=id,name=name,layer_id=manifest.parent.name+'_'+name,path=str(manifest.parent/layer['file']),source_path=str(ROOT/row['path']),parent_title=row['title'])
    raise ValueError((id,name))

def metrics(folder):
    paths=sorted(folder.glob('part_*.wav')); ys=[librosa.load(p,sr=22050)[0] for p in paths]
    onsets=[librosa.onset.onset_strength(y=y,sr=22050) for y in ys]
    chroma=[librosa.feature.chroma_stft(y=y,sr=22050) for y in ys]
    n=min(map(len,onsets)); c=min(x.shape[1] for x in chroma)
    correlation=float(np.corrcoef(onsets[0][:n],onsets[1][:n])[0,1])
    similarity=float(np.mean(np.sum(chroma[0][:,:c]*chroma[1][:,:c],axis=0)/(np.linalg.norm(chroma[0][:,:c],axis=0)*np.linalg.norm(chroma[1][:,:c],axis=0)+1e-9)))
    mix,sr=sf.read(folder/'mix.wav'); rms=float(np.sqrt(np.mean(mix*mix)))
    return dict(onset_correlation=correlation,frame_chroma_cosine=similarity,rms=rms,peak=float(np.max(abs(mix))),crest_db=float(20*np.log10(np.max(abs(mix))/max(rms,1e-9))))

def main():
    a='generated_a8b0128c9932'; b='generated_a5ffa198794d'; jazz='generated_2e63877f7592'
    cases={'rock_guitar_drums':[(a,'guitar'),(b,'drums')],'rock_guitar_guitar':[(a,'guitar'),(b,'guitar')],'rock_uncertain_key':[(a,'bass'),(b,'guitar')],'rock_guitar_bass':[(a,'guitar'),(b,'bass')],
           'rock_multiple':[(a,'guitar'),(a,'drums'),(b,'bass'),(b,'guitar')],
           'jazz_guitar_background':[(jazz,'guitar'),('jazz','other')],'cross_genre':[(a,'guitar'),(jazz,'drums')]}
    output=ROOT/'data/milestone7';output.mkdir(exist_ok=True); report={}; hashes={}
    for case,choices in cases.items():
        parts=[component(*c) for c in choices]
        for p in parts:
            for field in ('path','source_path'):hashes[p[field]]=hashlib.sha256(Path(p[field]).read_bytes()).hexdigest()
        job=dict(components=parts,parents=list(dict.fromkeys(p['sound_id'] for p in parts)),mode='balanced')
        results={}
        for label,runner in [('before',before),('after',after)]:
            folder=output/case/label;folder.mkdir(parents=True,exist_ok=True)
            if not (folder/'result.json').exists():runner(job,folder)
            results[label]=dict(result=json.loads((folder/'result.json').read_text()),metrics=metrics(folder),audio=str(folder/'mix.wav'))
        report[case]=results
        print(case, {k:v['metrics'] for k,v in results.items()},flush=True)
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in hashes.items())
    (output/'report.json').write_text(json.dumps(dict(cases=report,unchanged_source_hashes=hashes),indent=2))
    cards=''.join(f'<section><h2>{case.replace("_"," ")}</h2><p>Before: Milestone 6. After: Milestone 7, unchanged default recipe.</p><label>Before<audio controls src="{case}/before/mix.wav"></audio></label><label>After<audio controls src="{case}/after/mix.wav"></audio></label><p>Listening verdict pending. Measurements do not prove compatibility or audible ingredient purity.</p></section>' for case in report)
    (output/'listen.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>JamJar Milestone 7 A/B</title><style>body{font:17px system-ui;color:#521439;background:#fff9fc;max-width:1000px;margin:40px auto}section{padding:24px;border:1px solid #d5b4c6;margin:20px}audio{display:block;margin:12px}</style><h1>Milestone 7 listening record</h1><p>Existing cached sources; no new generation. Default audio is unchanged in these cases. Use corrected keys, offsets or preserve-pitch in the app to explore a different recipe.</p>'+cards+'<script>document.addEventListener("play",e=>document.querySelectorAll("audio").forEach(a=>{if(a!==e.target)a.pause()}),true)</script></html>')

if __name__=='__main__':main()
