"""Offline subprocess adapter; uses the existing model environments only."""
import argparse, hashlib, json, resource, sys, time
from pathlib import Path
import numpy as np
import subprocess

def read_audio(path):
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))['streams'][0]
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-f','f32le','-'])
    return np.frombuffer(raw,dtype='<f4').reshape(-1,int(info['channels'])),int(info['sample_rate'])

ROOT = Path(__file__).resolve().parents[1]

def run(source, folder, kind, prompt, model):
    start = time.perf_counter()
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if kind == 'demucs':
        sys.path.insert(0, str(ROOT / 'experiments/separation'))
        from separate import run as separate
        separate(source, folder)
        files = [(name, name, folder / f'{name}.wav') for name in ('vocals','drums','bass','guitar','piano','other')]
        model_name = 'htdemucs_6s'
        metal = None
    else:
        import mlx.core as mx
        from mlx_audio.sts.models.sam_audio import SAMAudio, save_audio
        folder.mkdir(parents=True, exist_ok=False)
        model_name = f'sam-audio-{model}-fp16'
        engine = SAMAudio.from_pretrained(str(ROOT / 'experiments/sam_audio/models' / model_name))
        mx.random.seed(42)
        mx.reset_peak_memory()
        result = engine.separate(audios=[str(source)], descriptions=[prompt], ode_decode_chunk_size=50,
                                ode_opt={'method':'midpoint','step_size':1/16})
        mx.eval(result.target, result.residual)
        for name in ('target','residual'):
            save_audio(getattr(result, name)[0], str(folder / f'{name}.wav'), sample_rate=engine.sample_rate)
        metal = mx.get_peak_memory()
        files = [('target', 'Custom layer · ' + prompt, folder/'target.wav'), ('residual','Residual · '+prompt,folder/'residual.wav')]
    original, original_rate = read_audio(source)
    base_rms = max(float(np.sqrt(np.mean(original**2))), 1e-12)
    layers = []
    for name, label, path in files:
        signal, rate = read_audio(path)
        if not np.isfinite(signal).all() or abs(len(signal)/rate-len(original)/original_rate) > .05:
            raise ValueError('Invalid or misaligned stem')
        rms = max(float(np.sqrt(np.mean(signal**2))), 1e-12)
        relative = float(20*np.log10(rms/base_rms))
        layers.append(dict(id=name, name=label, file=path.name, duration=len(signal)/rate,
                           sample_rate=rate, channels=signal.shape[1], silent=relative < -45,
                           relative_db=relative, custom=kind=='sam', residual=name=='residual',
                           peaks=[float(np.max(np.abs(x))) for x in np.array_split(signal,80)],
                           sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    assert hashlib.sha256(source.read_bytes()).hexdigest() == digest
    manifest = dict(source_sha256=digest, operation='extraction', model=model_name, prompt=prompt,
                    processing_seconds=time.perf_counter()-start, peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    metal_peak_bytes=metal, layers=layers)
    if kind == 'sam':
        from audio_quality import assess
        manifest['quality'] = assess(source, folder/'target.wav', folder/'residual.wav')
    (folder/'manifest.json').write_text(json.dumps(manifest,indent=2))

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path); p.add_argument('folder',type=Path)
    p.add_argument('kind',choices=['demucs','sam']); p.add_argument('--prompt',default='')
    p.add_argument('--model',choices=['base','small'],default='base')
    a=p.parse_args(); run(a.source,a.folder,a.kind,a.prompt,a.model)
