"""Offline comparison of disposable and resident MLX inference on one audio file."""
import argparse
import os
import json
from pathlib import Path
import select
import subprocess
from threading import Lock, Timer
import time

ROOT = Path(__file__).resolve().parents[2]


class SamWorker:
    def __init__(self, idle_seconds=90):
        self.idle_seconds = idle_seconds
        self.lock = Lock()
        self.process = self.timer = None

    def _stop(self):
        if self.timer:
            self.timer.cancel()
            self.timer = None
        if self.process:
            self.process.kill()
            self.process.wait(timeout=5)
            self.process.stdin.close()
            self.process.stdout.close()
            self.process = None

    def close(self):
        with self.lock:
            self._stop()

    def _expire(self, owner):
        with self.lock:
            if self.timer is owner:
                self._stop()

    def _receive(self, timeout):
        if not select.select([self.process.stdout], [], [], timeout)[0]:
            raise TimeoutError('SAM worker exceeded its deadline')
        return json.loads(self.process.stdout.readline())

    def run(self, source, folder, prompt, model, env):
        queued = time.perf_counter()
        with self.lock:
            timings = {'worker_queue_seconds': time.perf_counter()-queued,
                       'process_startup_seconds': 0.0}
            if self.timer:
                self.timer.cancel()
                self.timer = None
            try:
                if self.process is None or self.process.poll() is not None:
                    self._stop()
                    start = time.perf_counter()
                    self.process = subprocess.Popen(
                        [str(ROOT/'experiments/sam_audio/.venv/bin/python'),
                         str(ROOT/'backend/separation_runner.py'), '--worker'],
                        env=env, cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                        stderr=subprocess.DEVNULL, bufsize=0,
                    )
                    if not self._receive(30).get('ready'):
                        raise ValueError('SAM worker failed to initialize')
                    timings['process_startup_seconds'] = time.perf_counter()-start
                request = json.dumps(dict(source=str(source), folder=str(folder), prompt=prompt, model=model))
                self.process.stdin.write((request+'\n').encode())
                response = self._receive(240)
                if not response.get('ok'):
                    raise ValueError('SAM worker could not complete the extraction')
            except (OSError, ValueError, subprocess.SubprocessError):
                self._stop()
                raise
            timer = Timer(self.idle_seconds, lambda: self._expire(timer))
            timer.daemon = True
            self.timer = timer
            timer.start()
            return timings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--prompt',default='tenor saxophone')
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
                        'sam','--prompt',args.prompt], env=env, stdout=log, stderr=log,
                       check=True, timeout=240)
        results['disposable'] = {'wall_seconds':time.perf_counter()-start}
    worker = SamWorker(idle_seconds=8)
    try:
        for label in ('cold','warm'):
            start = time.perf_counter()
            results[label] = worker.run(source,output/label,args.prompt,'base',env)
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
