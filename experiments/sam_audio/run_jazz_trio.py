"""Isolated SAM Audio Small FP16 MLX comparison on the existing jazz trio."""

import hashlib
import json
import resource
import time
from pathlib import Path

from mlx_audio.sts.models.sam_audio import SAMAudio, save_audio


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "experiments/open_vocab/input/generated_jazz_trio.wav"
MODEL = ROOT / "experiments/sam_audio/models/sam-audio-small-fp16"
RUNS = ROOT / "experiments/sam_audio/runs/jazz_trio"


def rss_mb() -> float:
    # macOS reports ru_maxrss in bytes.
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main() -> None:
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)
    start = time.perf_counter()
    model = SAMAudio.from_pretrained(str(MODEL))
    model_load_seconds = time.perf_counter() - start
    results = []
    for prompt in ("saxophone", "flute"):
        out_dir = RUNS / prompt
        out_dir.mkdir(parents=True, exist_ok=True)
        started = time.perf_counter()
        result = model.separate(
            audios=[str(SOURCE)],
            descriptions=[prompt],
            ode_decode_chunk_size=50,
        )
        target_path = out_dir / "target.wav"
        residual_path = out_dir / "residual.wav"
        save_audio(result.target[0], str(target_path), sample_rate=model.sample_rate)
        save_audio(result.residual[0], str(residual_path), sample_rate=model.sample_rate)
        elapsed = time.perf_counter() - started
        results.append(
            {
                "prompt": prompt,
                "target": str(target_path.relative_to(ROOT)),
                "residual": str(residual_path.relative_to(ROOT)),
                "inference_seconds": round(elapsed, 3),
                "peak_rss_mb": round(rss_mb(), 1),
            }
        )
    report = {
        "source": str(SOURCE.relative_to(ROOT)),
        "source_sha256": sha256(SOURCE),
        "model": str(MODEL.relative_to(ROOT)),
        "sample_rate": model.sample_rate,
        "model_load_seconds": round(model_load_seconds, 3),
        "results": results,
        "notes": [
            "MLX execution on Apple Metal",
            "Original source was not modified",
            "Residual is the model's complementary output, not a guaranteed perfect null",
        ],
    }
    (RUNS / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
