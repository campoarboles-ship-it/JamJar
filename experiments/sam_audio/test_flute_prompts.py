"""Offline prompt comparison; existing baseline files are only hashed."""
import os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
os.environ['HF_HUB_CACHE'] = str(ROOT / 'experiments/sam_audio/hf-cache/hub')
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
import hashlib, json, time, resource
import mlx.core as mx
from mlx_audio.sts.models.sam_audio import SAMAudio, save_audio

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    source = ROOT / 'experiments/open_vocab/input/generated_jazz_trio.wav'
    baselines = [source]
    for folder in ('experiments/sam_audio/runs/jazz_trio', 'experiments/open_vocab/runs/jazz_trio'):
        baselines.extend((ROOT / folder).glob('*/*.wav'))
    hashes = {str(p.relative_to(ROOT)): digest(p) for p in baselines}
    out = ROOT / 'experiments/sam_audio/runs/flute_prompt_comparison'
    out.mkdir(exist_ok=False)
    report = {'baseline_sha256': hashes, 'results': []}
    model = SAMAudio.from_pretrained(str(ROOT / 'experiments/sam_audio/models/sam-audio-small-fp16'))
    configs = [('flute',16), ('high-pitched flute melody',16), ('concert flute',16), ('breathy flute',16), ('flute',32)]
    for prompt, steps in configs:
        folder = out / (prompt.replace(' ', '_') + f'_{steps}_steps')
        folder.mkdir()
        mx.random.seed(42)
        mx.reset_peak_memory()
        start = time.perf_counter()
        result = model.separate(audios=[str(source)], descriptions=[prompt], ode_decode_chunk_size=50, ode_opt={'method':'midpoint','step_size':1/steps})
        mx.eval(result.target, result.residual)
        elapsed = time.perf_counter()-start
        for name in ('target','residual'):
            save_audio(getattr(result,name)[0], str(folder / f'{name}.wav'), sample_rate=model.sample_rate)
        row = {'prompt':prompt,'steps':steps,'seed':42,'seconds':elapsed,'metal_peak_bytes':mx.get_peak_memory(),'process_peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'folder':str(folder.relative_to(ROOT))}
        report['results'].append(row)
        print(json.dumps(row), flush=True)
        (out/'report.json').write_text(json.dumps(report,indent=2))
    report['baselines_unchanged'] = all(digest(ROOT/p)==h for p,h in hashes.items())
    (out/'report.json').write_text(json.dumps(report,indent=2))

if __name__ == '__main__':
    main()
