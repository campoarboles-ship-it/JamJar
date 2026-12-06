"""Resident SAM adapter with serialized requests, timeouts and idle eviction."""
import atexit
import json
from pathlib import Path
import select
import subprocess
from threading import Lock, Timer
import time

ROOT = Path(__file__).resolve().parents[1]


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

    def run(self, source, folder, prompt, model, env, explicit_noise=False):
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
                request = json.dumps(dict(source=str(source),folder=str(folder),prompt=prompt,model=model,
                                          explicit_noise=explicit_noise))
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


SAM_WORKER = SamWorker()
atexit.register(SAM_WORKER.close)
