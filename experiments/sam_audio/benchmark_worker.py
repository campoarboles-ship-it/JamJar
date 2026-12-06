"""Offline comparison of disposable and resident MLX inference on one audio file."""
import argparse
import os
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
if __package__ in (None,''):
    sys.path.insert(0,str(ROOT))
from backend.sam_worker import SamWorker



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--prompt',default='tenor saxophone')
    parser.add_argument('--explicit-noise',action='store_true')
    args = parser.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    output.mkdir(parents=True,exist_ok=False)
    env = {**os.environ, 'HF_HUB_OFFLINE':'1', 'TRANSFORMERS_OFFLINE':'1'}
    env.pop('STABILITY_API_KEY',None)
    results = {}
    with (output/'disposable.log').open('w') as log:
        start = time.perf_counter()
        subprocess.run([str(ROOT/'experiments/sam_audio/.venv/bin/python'),
                        str(ROOT/'backend/separation_runner.py'), str(source), str(output/'disposable'),
                        'sam','--prompt',args.prompt]+(['--explicit-noise'] if args.explicit_noise else []), env=env, stdout=log, stderr=log,
                       check=True, timeout=240)
        results['disposable'] = {'wall_seconds':time.perf_counter()-start}
    worker = SamWorker(idle_seconds=8)
    try:
        for label in ('cold','warm'):
            start = time.perf_counter()
            results[label] = worker.run(source,output/label,args.prompt,'base',env,explicit_noise=args.explicit_noise)
            results[label]['wall_seconds'] = time.perf_counter()-start
        time.sleep(9)
        evicted = worker.process is None
    finally:
        worker.close()
    for label, result in results.items():
        manifest = json.loads((output/label/'manifest.json').read_text())
        result.update({key:manifest[key] for key in ('processing_seconds','peak_rss_bytes',
                                                     'metal_peak_bytes','timings','quality')})
        result['hashes'] = [layer['sha256'] for layer in manifest['layers']]
    summary = json.dumps({'results':results,'idle_eviction_verified':evicted},indent=2)
    (output/'benchmark.json').write_text(summary+'\n')
    print(summary)


if __name__ == '__main__':
    main()
