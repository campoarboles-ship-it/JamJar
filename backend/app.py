from __future__ import annotations

from array import array
from functools import lru_cache
import json
from pathlib import Path
import uuid
import wave
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from backend.layers import router

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from experiments.test_generation import ExperimentError, generate_audio_file

ROOT = Path(__file__).resolve().parents[1]
GENERATED_DIR = ROOT / "data" / "generated_audio"
GENERATED_INDEX = GENERATED_DIR / "index.json"

app = FastAPI(title="JamJar local generation")

FIXTURES = [
    ("acoustic", "Sunday, slowly", "Warm acoustic guitar, soft piano and bass. An intimate idea with room to breathe.", "Acoustic · Nostalgic", "experiments/outputs/20261205T161254Z_05500f65/sound_1_35ce2da4.wav", "Acoustic guitar-led music with soft piano and warm bass, nostalgic and intimate, approximately 90 BPM, A minor."),
    ("electronic", "Somewhere after dark", "Dreamy electronics, ambient synth textures and a more prominent rhythmic pulse.", "Electronic · Dreamy", "experiments/outputs/20261205T161321Z_15160f12/sound_2_a7546e50.wav", "Dreamy electronic music with prominent drums, ambient synths and bass, approximately 90 BPM, A minor."),
    ("jazz", "A little closer", "An intimate jazz sketch led by saxophone and fingerpicked guitar.", "Jazz · Intimate", "experiments/open_vocab/input/generated_jazz_trio.wav", "An intimate acoustic jazz trio recording featuring three clearly distinguishable instruments playing simultaneously: a warm tenor saxophone playing a sustained melodic phrase, a bright flute playing a higher-register countermelody, and a clean fingerpicked acoustic guitar playing rhythmic chords. All three instruments remain audible throughout. Sparse arrangement, balanced mix, minimal reverb, no drums, no bass, no piano, no vocals."),
]


def _load_generated() -> list[dict]:
    try:
        raw = json.loads(GENERATED_INDEX.read_text())
        return raw if isinstance(raw, list) else []
    except (OSError, ValueError):
        return []


GENERATED = _load_generated()
GENERATION_POOL = ThreadPoolExecutor(max_workers=2)
INDEX_LOCK = Lock()


def _save_generated() -> None:
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    temporary = GENERATED_INDEX.with_suffix(".tmp")
    temporary.write_text(json.dumps(GENERATED, indent=2) + "\n")
    temporary.replace(GENERATED_INDEX)


def _fixture_row(sound_id: str) -> dict | None:
    for row_id, title, description, tags, path, prompt in FIXTURES:
        if row_id == sound_id:
            return {"id": row_id, "title": title, "description": description,
                    "tags": tags, "path": path, "fixture": True, "prompt": prompt,
                    "provenance": "Previously generated · Stable Audio"}
    return None


def _row(sound_id: str) -> dict:
    fixture = _fixture_row(sound_id)
    if fixture:
        path = ROOT / fixture["path"]
        if not path.is_file():
            raise HTTPException(404, "Local fixture is missing")
        return fixture
    for generated in GENERATED:
        if generated.get("id") == sound_id:
            row = dict(generated)
            path = ROOT / row["path"]
            if not path.is_file():
                raise HTTPException(404, "Generated audio is missing")
            return row
    raise HTTPException(404, "Unknown sound")


@app.get("/api/health")
def health():
    return {"status": "ok", "mode": "local-generation"}


@lru_cache
def metadata(sound_id: str):
    path = ROOT / _row(sound_id)["path"]
    with wave.open(str(path)) as audio:
        duration = audio.getnframes() / audio.getframerate()
        if audio.getsampwidth() != 2:
            raise HTTPException(422, "Unsupported WAV encoding")
        values = array("h", audio.readframes(audio.getnframes()))
    step = max(1, len(values) // 80)
    peaks = [max(abs(v) for v in values[i:i + step]) / 32768 for i in range(0, len(values), step)][:80]
    return duration, peaks


def _public_sound(row: dict) -> dict:
    duration, peaks = metadata(row["id"])
    lineage = row.get("lineage") or {}
    if row.get("simulated") or lineage.get("simulated"):
        origin = "simulated"
    elif lineage.get("operation") == "transformation + mixing":
        origin = "mixed"
    elif row.get("fixture"):
        origin = "fixture"
    elif row.get("generation") or "Stable Audio" in row.get("provenance", ""):
        origin = "generated"
    else:
        origin = "local"
    return {
        "id": row["id"], "title": row["title"], "description": row["description"],
        "tags": row["tags"], "duration": duration, "peaks": peaks,
        "audio_url": f"/api/sounds/{row['id']}/audio", "provenance": row["provenance"],
        "fixture": bool(row.get("fixture", False)), "prompt": row.get("prompt"),
        "lineage": row.get("lineage"),
        "origin": origin,
        "target_duration_seconds": (lineage.get("render") or {}).get("duration_target") if origin == "mixed" else row.get("target_duration_seconds"),
    }


@app.get("/api/sounds")
def sounds():
    rows = [_fixture_row(row[0]) for row in FIXTURES]
    rows.extend(GENERATED)
    result = []
    for row in rows:
        if row and (ROOT / row["path"]).is_file():
            result.append(_public_sound(row))
    return result


@app.get("/api/sounds/{sound_id}/audio")
def audio(sound_id: str):
    path = ROOT / _row(sound_id)["path"]
    return FileResponse(path, media_type="audio/wav")


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=2000)
    count: int = 2
    duration: int = Field(default=15, ge=12, le=15)


@app.post("/api/generate")
def generate(request: GenerateRequest):
    prompt = request.prompt.strip()
    if not prompt:
        raise HTTPException(422, "Describe the sound you want to explore")
    # Keep the full product choices in the UI, but cap this hackathon endpoint at
    # two paid requests so an accidental click cannot spend a larger batch.
    if request.count not in (2,5,10,20):
        raise HTTPException(400, "Choose 2, 5, 10 or 20 references")

    references: list[dict] = []
    errors: list[str] = []
    def one(index):
        sound_id = f"generated_{uuid.uuid4().hex[:12]}"
        target = GENERATED_DIR / f"{sound_id}.wav"
        GENERATED_DIR.mkdir(parents=True, exist_ok=True)
        try:
            report = generate_audio_file(prompt, request.duration, target)
        except (ExperimentError, OSError):
            # Keep provider details out of the browser and preserve any earlier success.
            return None, f"Reference {index + 1} could not be created."
        item = {
            "id": sound_id, "title": f"Sound Idea {index + 1}",
            "description": prompt, "tags": "Generated · Stable Audio",
            "path": str(target.relative_to(ROOT)), "fixture": False,
            "prompt": prompt, "provenance": "Generated by Stable Audio · local WAV",
            "target_duration_seconds": request.duration,
            "generation": {"duration_seconds": report.get("submission_to_completion_seconds"),
                           "audio_metadata": report.get("audio_metadata"),
                           "sha256": report.get("sha256")},
        }
        with INDEX_LOCK:
            GENERATED.append(item)
            _save_generated()
        return _public_sound(item), None
    futures = [GENERATION_POOL.submit(one, index) for index in range(request.count)]
    for future in futures:
        reference, error = future.result()
        if reference: references.append(reference)
        if error: errors.append(error)
    if not references:
        raise HTTPException(502, "JamJar couldn't connect to the generation service.")
    return {"references": references, "errors": errors}

app.include_router(router(lambda sound_id: ROOT / _row(sound_id)['path'], _row))

from backend.combinations import router as combination_router
def register_combination(item):
    with INDEX_LOCK:
        if not any(x['id']==item['id'] for x in GENERATED):
            GENERATED.append(item)
            _save_generated()
app.include_router(combination_router(_row, _public_sound, register_combination))
