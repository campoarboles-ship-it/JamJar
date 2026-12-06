"""Single-clip AudioSep CPU experiment using the ailia-models ONNX export."""
import argparse
import hashlib
import json
from pathlib import Path
import resource
from time import perf_counter

import numpy as np
import onnxruntime as ort
from scipy.signal import get_window, istft, resample_poly, stft
from scipy.special import expit
import soundfile as sf
from tokenizers import Tokenizer


def extract(source, prompt, folder):
    started = perf_counter()
    models = Path(__file__).resolve().parent / ".models"
    ort.disable_telemetry_events()
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    options.log_severity_level = 3
    def session(name):
        return ort.InferenceSession(str(models / name), options, providers=["CPUExecutionProvider"])

    encoder = session("audiosep_text.onnx")
    separator = session("audiosep_resunet.onnx")
    tokens = Tokenizer.from_file(str(models / "tokenizer.json")).encode(prompt)
    original_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    original, rate = sf.read(source, dtype="float32", always_2d=True)
    if rate != 44100:
        raise ValueError("This experiment expects the original 44.1 kHz recording")
    mix = resample_poly(original.mean(axis=1), 320, 441)
    infer_start = perf_counter()
    query, = encoder.run(None, {"input_ids": np.array([tokens.ids], np.int64),
                                "attention_mask": np.array([tokens.attention_mask], np.int64)})
    # Follow the export's centered reflect-padded STFT and per-frequency normalization.
    window = get_window("hann", 2048).astype("float32")
    _, _, spectrum = stft(np.pad(mix, 1024, mode="reflect"), window=window,
                          nperseg=2048, noverlap=1728, boundary=None, padded=False)
    magnitude = np.maximum(abs(spectrum.T) * window.sum(), 1e-5)
    norm = (magnitude - magnitude.mean(axis=0)) / (magnitude.std(axis=0) + 1e-5)
    features = np.pad(norm[:, :-1], ((0, -len(norm) % 32), (0, 0)))[None, None]
    maps, = separator.run(None, {"query": query, "mag": features})
    amplitude, real, imag = maps[0, :, :len(magnitude), :]
    rotation = np.exp(1j * np.angle(np.tanh(real) + 1j * np.tanh(imag)))
    estimate = spectrum * (expit(amplitude) * rotation).T
    _, target = istft(estimate, window=window, nperseg=2048, noverlap=1728, boundary=True)
    if target.shape != mix.shape or not np.isfinite(target).all() or not np.any(target):
        raise ValueError("Invalid target shape or samples")
    inference_time = perf_counter() - infer_start
    residual = mix - target
    folder.mkdir(parents=True, exist_ok=False)
    sf.write(folder / "target.wav", target, 32000, subtype="FLOAT")
    sf.write(folder / "residual.wav", residual, 32000, subtype="FLOAT")
    assert hashlib.sha256(source.read_bytes()).hexdigest() == original_hash
    report = {"operation": "pretrained text-conditioned extraction", "model": "AudioSep (ailia ONNX export)",
              "query": prompt, "source": str(source.resolve()), "source_sha256": original_hash,
              "audio_domain": "mono 32000 Hz", "frames": len(target), "residual": "mono input minus estimate",
              "inference_seconds": inference_time, "total_seconds_including_io_and_model_load": perf_counter()-started,
              "cpu_threads": 4, "process_peak_rss_mib_macos": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20,
              "onnxruntime": ort.__version__}
    (folder / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("prompt")
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    extract(args.source, args.prompt, args.folder)
