"""Signal-only rejection checks, run inside the existing NumPy model environment."""
import json
import subprocess
import sys
import numpy as np

SIGNAL_CHECK_VERSION = 2


def mono(path):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path),
                                   '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'])
    return np.frombuffer(raw, dtype='<f4').astype(np.float64)


def assess(source, target, residual):
    source, target, residual = map(mono, (source, target, residual))
    if not all(np.isfinite(x).all() for x in (source, target, residual)):
        return dict(accepted=False, reason='Non-finite samples')
    if not min(map(len, (source, target, residual))) or max(map(len, (source, target, residual))) - min(map(len, (source, target, residual))) > 800:
        return dict(accepted=False, reason='Duration mismatch')
    n = min(map(len, (source, target, residual)))
    source, target, residual = source[:n], target[:n], residual[:n]
    rms = lambda x: float(np.sqrt(np.mean(x*x)))
    base = max(rms(source), 1e-12)
    target_rms, residual_rms = rms(target), rms(residual)
    ratio, residual_ratio = target_rms/base, residual_rms/base
    correlation = float(abs(np.dot(source, target)) / max(np.linalg.norm(source)*np.linalg.norm(target), 1e-12))
    overlap = float(abs(np.dot(residual, target)) / max(np.linalg.norm(residual)*np.linalg.norm(target), 1e-12))
    residual_correlation = float(np.dot(source, residual) / max(np.linalg.norm(source)*np.linalg.norm(residual), 1e-12))
    error = rms(source-target-residual)/base
    clipped = float(np.mean(np.abs(target) >= .999))
    reason = None
    failure_code = None
    if target_rms < .001 or ratio < .032:
        reason = 'Negligible target energy'
        failure_code = 'empty_target'
    elif ratio < .08 and residual_correlation >= .985:
        reason = 'Weak target and effectively unchanged remainder'
        failure_code = 'empty_target'
    elif ratio > 1.4: reason = 'Excessive target energy'
    elif correlation > .97 and ratio > .8: reason = 'Target duplicates its input'
    elif residual_ratio < .04: reason = 'No meaningful remainder'
    elif error > .5: reason = 'Target and residual poorly reconstruct the input'
    elif clipped > .01: reason = 'Excessive clipping'
    return dict(accepted=reason is None, reason=reason or 'Passed signal checks; instrument identity unverified',
                signal_check_version=SIGNAL_CHECK_VERSION,failure_code=failure_code,
                rms=target_rms, input_rms=base, residual_rms=residual_rms,
                target_ratio=ratio, residual_ratio=residual_ratio,
                relative_db=float(20*np.log10(max(ratio, 1e-12))),
                source_correlation=correlation, target_residual_correlation=overlap,
                residual_source_correlation=residual_correlation,
                reconstruction_error=error, clipped_fraction=clipped)


if __name__ == '__main__':
    print(json.dumps(assess(*sys.argv[1:4])))
