"""Offline subprocess adapter; uses the existing model environments only."""
import argparse, hashlib, json, resource, sys, time
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
import subprocess

def read_audio(path):
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))['streams'][0]
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-f','f32le','-'])
    return np.frombuffer(raw,dtype='<f4').reshape(-1,int(info['channels'])),int(info['sample_rate'])

ROOT = Path(__file__).resolve().parents[1]
ENGINES = {}
SAM_SETTINGS = dict(seed=42, solver='midpoint', step_size=1/16, decode_chunk_size=50)

def run(source, folder, kind, prompt, model, reuse=False, explicit_noise=False):
    start = time.perf_counter()
    timings = {}
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if kind == 'demucs':
        sys.path.insert(0, str(ROOT / 'experiments/separation'))
        from separate import run as separate
        phase = time.perf_counter()
        stream = json.loads(subprocess.check_output([
            'ffprobe','-v','error','-select_streams','a:0','-show_streams','-of','json',str(source)
        ]))['streams'][0]
        with TemporaryDirectory(dir=folder.parent,prefix='.demucs-input-') as temporary:
            prepared = source
            if (int(stream['sample_rate']),stream['channels']) != (44100,2):
                prepared = Path(temporary)/'input.wav'
                subprocess.run(['ffmpeg','-v','error','-i',str(source),'-ac','2','-ar','44100',
                                '-c:a','pcm_s16le',str(prepared)], check=True, timeout=45)
            timings['audio_preparation_seconds'] = time.perf_counter()-phase
            separate(prepared, folder)
        files = [(name, name, folder / f'{name}.wav') for name in ('vocals','drums','bass','guitar','piano','other')]
        model_name = 'htdemucs_6s'
        metal = None
    else:
        phase = time.perf_counter()
        import mlx.core as mx
        from mlx_audio.sts.models.sam_audio import SAMAudio, save_audio
        timings['import_seconds'] = time.perf_counter()-phase
        folder.mkdir(parents=True, exist_ok=False)
        model_name = f'sam-audio-{model}-fp16'
        phase = time.perf_counter()
        engine = ENGINES.get(model_name)
        timings['model_reused'] = engine is not None
        if engine is None:
            ENGINES.clear()
            mx.clear_cache()
            model_path = ROOT/'experiments/sam_audio/models'/model_name
            if not (model_path/'config.json').is_file():
                raise FileNotFoundError('Local SAM checkpoint is unavailable')
            engine = SAMAudio.from_pretrained(str(model_path))
            if reuse:
                ENGINES[model_name] = engine
        timings['model_load_seconds'] = time.perf_counter()-phase
        mx.random.seed(SAM_SETTINGS['seed'])
        mx.reset_peak_memory()
        phase = time.perf_counter()
        batch = engine.processor(audios=[str(source)], descriptions=[prompt])
        mx.eval(batch.audios)
        noise = None
        if explicit_noise:
            frames = engine.audio_codec.wav_idx_to_feature_idx(batch.audios.shape[-1])
            channels = 2 * engine.audio_codec.config.codebook_dim
            noise = mx.random.normal((1,frames,channels),key=mx.random.key(SAM_SETTINGS['seed']),dtype=engine.dtype)
            mx.eval(noise)
        timings['audio_preparation_seconds'] = time.perf_counter()-phase
        phase = time.perf_counter()
        result = engine.separate(audios=batch.audios, descriptions=batch.descriptions, sizes=batch.sizes,
                                 anchor_ids=batch.anchor_ids, anchor_alignment=batch.anchor_alignment, noise=noise,
                                 ode_decode_chunk_size=SAM_SETTINGS['decode_chunk_size'],
                                 ode_opt={'method':SAM_SETTINGS['solver'],'step_size':SAM_SETTINGS['step_size']})
        mx.eval(result.target, result.residual)
        timings['inference_seconds'] = time.perf_counter()-phase
        phase = time.perf_counter()
        for name in ('target','residual'):
            save_audio(getattr(result, name)[0], str(folder / f'{name}.wav'), sample_rate=engine.sample_rate)
        timings['wav_write_seconds'] = time.perf_counter()-phase
        metal = mx.get_peak_memory()
        files = [('target', 'Custom layer · ' + prompt, folder/'target.wav'), ('residual','Residual · '+prompt,folder/'residual.wav')]
    phase = time.perf_counter()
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
                    metal_peak_bytes=metal, layers=layers, timings=timings)
    if kind == 'sam':
        from audio_quality import assess
        manifest['quality'] = assess(source, folder/'target.wav', folder/'residual.wav')
        timings['quality_seconds'] = time.perf_counter()-phase
        settings = dict(SAM_SETTINGS)
        if explicit_noise:
            settings['noise'] = 'explicit-key'
        manifest.update(settings=settings, timings=timings)
    manifest['processing_seconds'] = time.perf_counter()-start
    (folder/'manifest.json').write_text(json.dumps(manifest,indent=2))

def serve():
    print(json.dumps({'ready': True}), flush=True)
    for line in sys.stdin:
        try:
            request = json.loads(line)
            with redirect_stdout(sys.stderr):
                run(Path(request['source']), Path(request['folder']), 'sam',
                    request['prompt'], request['model'], reuse=True,explicit_noise=request.get('explicit_noise',False))
        except Exception:
            print(json.dumps({'ok': False}), flush=True)
        else:
            print(json.dumps({'ok': True}), flush=True)

if __name__ == '__main__':
    if sys.argv[1:] == ['--worker']:
        serve()
        sys.exit(0)
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path); p.add_argument('folder',type=Path)
    p.add_argument('kind',choices=['demucs','sam']); p.add_argument('--prompt',default='')
    p.add_argument('--model',choices=['base','small'],default='base')
    p.add_argument('--explicit-noise',action='store_true')
    a=p.parse_args(); run(a.source,a.folder,a.kind,a.prompt,a.model,explicit_noise=a.explicit_noise)
