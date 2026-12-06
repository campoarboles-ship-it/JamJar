"""Offline Step 2B. Run once per 44.1 kHz stereo input, with a fresh output folder."""
import argparse
import hashlib
import json
import resource
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from demucs.apply import apply_model
from demucs.states import load_model
from scipy.signal import correlate


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rms(x):
    return np.sqrt(np.mean(np.square(x, dtype=np.float64)))


def run(source, folder):
    start = time.perf_counter()
    torch.set_num_threads(4)
    weights = Path(__file__).resolve().parent / ".models/5c90dfd2-34c22ccb.th"
    checksum = digest(weights)
    if checksum != "34c22ccb381c6f9fdbf324f04e1e2fe21aaaf293f5ded163a162697ff9a02ddd":
        raise ValueError("Unexpected Demucs checkpoint checksum")
    model = load_model(torch.load(weights, map_location="cpu", weights_only=False)).eval()
    source_hash = digest(source)
    mix, rate = sf.read(source, dtype="float32", always_2d=True)
    if rate != model.samplerate or mix.shape[1] != model.audio_channels:
        raise ValueError("Experiment requires a native 44.1 kHz stereo input")
    folder.mkdir(parents=True, exist_ok=False)
    tensor = torch.from_numpy(mix.T.copy())
    ref = tensor.mean(0)
    mean, scale = ref.mean(), ref.std()
    inference = time.perf_counter()
    with torch.inference_mode():
        stems = apply_model(model, ((tensor - mean) / scale)[None], device="cpu",
                            shifts=0, split=True, overlap=0.25)[0] * scale + mean
    inference = time.perf_counter() - inference
    details = {}
    summed = np.zeros_like(mix, dtype=np.float64)
    for name, stem in zip(model.sources, stems, strict=True):
        path = folder / f"{name}.wav"
        sf.write(path, stem.T.numpy(), rate, subtype="FLOAT")
        audio, stem_rate = sf.read(path, always_2d=True)
        if stem_rate != rate or audio.shape != mix.shape or not np.isfinite(audio).all():
            raise ValueError(f"Invalid stem: {name}")
        summed += audio
        details[name] = {"sha256": digest(path), "rms_db_relative_to_mix":
                         round(float(20 * np.log10(max(rms(audio), 1e-12) / rms(mix))), 2)}
    sf.write(folder / "recombined.wav", summed, rate, subtype="FLOAT")
    # Positive lag means the raw reconstructed waveform is late.
    lags = [int(np.argmax(correlate(summed[:, i], mix[:, i], method="fft")) - len(mix) + 1)
            for i in range(mix.shape[1])]
    assert digest(source) == source_hash
    report = {"source": str(source.resolve()), "source_sha256": source_hash,
              "model": "htdemucs_6s", "checkpoint_sha256": checksum, "operation": "extraction",
              "device": "cpu", "threads": 4, "shifts": 0, "overlap": 0.25,
              "sample_rate": rate, "frames_per_channel": len(mix), "channels": mix.shape[1],
              "stems": details, "reconstruction_lag_samples_L_R": lags,
              "reconstruction_snr_db": float(20 * np.log10(rms(mix) / rms(mix - summed))),
              "reconstruction_correlation": float(np.corrcoef(mix.ravel(), summed.ravel())[0, 1]),
              "inference_seconds": inference, "processing_seconds_including_load_and_checks": time.perf_counter()-start,
              "process_peak_rss_mib_macos": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20}
    (folder / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    run(args.source, args.folder)
