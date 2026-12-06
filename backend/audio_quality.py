"""Signal-only rejection checks, run inside the existing NumPy model environment."""
import json
import subprocess
import sys
import numpy as np


def mono(path):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path),
                                   '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'])
    return np.frombuffer(raw, dtype='<f4').astype(np.float64)


def assess(source, target, residual):
    source, target, residual = map(mono, (source, target, residual))
    if not all(np.isfinite(x).all() for x in (source, target, residual)):
        return dict(accepted=False, reason='Non-finite samples')
    if max(map(len, (source, target, residual))) - min(map(len, (source, target, residual))) > 800:
        return dict(accepted=False, reason='Duration mismatch')
    n = min(map(len, (source, target, residual)))
    source, target, residual = source[:n], target[:n], residual[:n]
    rms = lambda x: float(np.sqrt(np.mean(x*x)))
    base = max(rms(source), 1e-12)
    ratio = rms(target)/base
    correlation = float(abs(np.dot(source, target)) / max(np.linalg.norm(source)*np.linalg.norm(target), 1e-12))
    error = rms(source-target-residual)/base
    clipped = float(np.mean(np.abs(target) >= .999))
    reason = None
    if rms(target) < .001 or ratio < .032: reason = 'Negligible target energy'
    elif ratio > 1.4: reason = 'Excessive target energy'
    elif correlation > .97 and ratio > .8: reason = 'Target duplicates its input'
    elif rms(residual)/base < .04: reason = 'No meaningful remainder'
    elif error > .5: reason = 'Target and residual poorly reconstruct the input'
    elif clipped > .01: reason = 'Excessive clipping'
    return dict(accepted=reason is None, reason=reason or 'Passed signal checks; instrument identity unverified',
                rms=rms(target), relative_db=float(20*np.log10(max(ratio, 1e-12))),
                source_correlation=correlation, reconstruction_error=error, clipped_fraction=clipped)


if __name__ == '__main__':
    print(json.dumps(assess(*sys.argv[1:4])))
