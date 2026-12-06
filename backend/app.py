from __future__ import annotations

from array import array
from functools import lru_cache
import json
from pathlib import Path
import uuid
import wave
from concurrent.futures import ThreadPoolExecutor,as_completed
from threading import Lock
from time import perf_counter
from datetime import datetime, timezone
from backend.layers import LayerService,router,write_json
from backend.batch_plan import active_plan
from backend.storage import ROOT,DATA_DIR

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from experiments.test_generation import ExperimentError, generate_audio_file

GENERATED_DIR = DATA_DIR / "generated_audio"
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
ACTIVE_BATCHES = set()


def batch_path(batch_id):
    return GENERATED_DIR / 'batches' / f'{batch_id.hex}.json'

def read_batch(path):
    result=json.loads(path.read_text())
    result.setdefault('created_at',datetime.fromtimestamp(path.stat().st_ctime,timezone.utc).isoformat())
    if result['status']=='running' and result['id'] not in ACTIVE_BATCHES:
        result['status']='interrupted'
    known={row['id']:row for row in GENERATED if row.get('batch_id')==result['id']}
    result['reference_ids']=sorted(known,key=lambda id:known[id].get('batch_order',0))
    return result

@app.get('/api/generation-batches')
def generation_batches():
    with INDEX_LOCK:
        return [read_batch(path) for path in sorted((GENERATED_DIR/'batches').glob('*.json'),
                                                   key=lambda p:p.stat().st_mtime,reverse=True)]

@app.get('/api/generation-batches/{batch_id}')
def generation_batch(batch_id: uuid.UUID, include_references: bool=False):
    path=batch_path(batch_id)
    if not path.exists():
        raise HTTPException(404,'Unknown generation batch')
    with INDEX_LOCK:
        batch = read_batch(path)
        known = {row['id']:row for row in GENERATED if row.get('batch_id')==batch['id']} if include_references else {}
    if include_references:
        batch['references'] = [_public_sound(known[id]) for id in batch['reference_ids']
                               if id in known and (ROOT/known[id]['path']).is_file()]
    return batch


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
        "duration_deviation_seconds": round(duration-row["target_duration_seconds"],4) if row.get("generation") and row.get("target_duration_seconds") else None,
        "origin": origin,
        "batch_id": row.get("batch_id"),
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


def add_instrument_pilot():
    folder = ROOT/'data/add_instrument_pilot/jazz-soft-piano'
    report_path=folder/'report.json'
    audio_path=folder/'transformed-preview.wav'
    if not report_path.is_file() or not audio_path.is_file():
        raise HTTPException(404,'The approved pilot preview is unavailable on this machine.')
    report=json.loads(report_path.read_text())
    pilot=report['sounds']['pilot']
    if pilot['status']!='succeeded':
        raise HTTPException(404,'The pilot did not produce a validated preview.')
    return pilot,audio_path


@app.get('/api/experiments/add-instrument')
def instrument_preview():
    pilot,_=add_instrument_pilot()
    return dict(source_id='jazz',source_url='/api/sounds/jazz/audio',
                audio_url='/api/experiments/add-instrument/audio',
                kind='transformed_mix',layer_eligible=False,
                duration=float(pilot['audio_metadata']['format']['duration']),
                settings=pilot['parameters'])


@app.get('/api/experiments/add-instrument/audio')
def instrument_preview_audio():
    _,path=add_instrument_pilot()
    return FileResponse(path,media_type='audio/wav')


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=2000)
    count: int = Field(default=2,strict=True,ge=1,le=20)
    duration: float = Field(default=15,strict=True,ge=1,le=380,multiple_of=.001)
    batch_id: uuid.UUID|None=None


@app.post("/api/generate")
def generate(request: GenerateRequest):
    prompt = request.prompt.strip()
    if not prompt:
        raise HTTPException(422, "Describe the sound you want to explore")

    batch_id=request.batch_id or uuid.uuid4()
    path=batch_path(batch_id)
    batch=dict(id=batch_id.hex,prompt=prompt,count=request.count,duration=request.duration,
               created_at=datetime.now(timezone.utc).isoformat(),
               status='running',reference_ids=[],errors=[],plan=active_plan(prompt,request.count))
    with INDEX_LOCK:
        if path.exists():
            raise HTTPException(409,'This batch was already submitted. Open its recorded results.')
        path.parent.mkdir(parents=True,exist_ok=True)
        write_json(path,batch)
        ACTIVE_BATCHES.add(batch_id.hex)

    references: dict[int,dict] = {}
    queued_since = perf_counter()
    def one(index):
        queue_seconds = perf_counter()-queued_since
        sound_id = f"generated_{uuid.uuid4().hex[:12]}"
        target = GENERATED_DIR / f"{sound_id}.wav"
        GENERATED_DIR.mkdir(parents=True, exist_ok=True)
        try:
            provider_prompt=batch['plan']['provider_prompts'][index]
            report = generate_audio_file(provider_prompt, request.duration, target)
        except (ExperimentError, OSError):
            # Keep provider details out of the browser and preserve any earlier success.
            return None, f"Reference {index + 1} could not be created."
        item = {
            "id": sound_id, "title": f"Sound Idea {index + 1}",
            "description": prompt, "tags": "Generated · Stable Audio",
            "path": str(target.relative_to(ROOT)), "fixture": False,
            "prompt": prompt, "provenance": "Generated by Stable Audio · local WAV",
            "target_duration_seconds": request.duration,
            "batch_id": batch_id.hex,
            "batch_order": index,
            "generation": {"provider_prompt": provider_prompt, "plan_version": batch['plan']['version'],
                           "duration_seconds": report.get("submission_to_completion_seconds"),
                           "audio_metadata": report.get("audio_metadata"),
                           "timings": {k:report.get(k) for k in ('provider_wait_observed_seconds','download_seconds',
                                                                 'wav_write_validation_seconds')},
                           "queue_seconds": queue_seconds,
                           "sha256": report.get("sha256")},
        }
        register_combination(item)
        return _public_sound(item), None
    try:
        futures = {GENERATION_POOL.submit(one, index):index for index in range(request.count)}
        for future in as_completed(futures):
            index=futures[future]
            try:reference,error=future.result()
            except Exception:reference,error=None,f'Reference {index+1} could not be created.'
            if reference:references[index]=reference
            if error:batch['errors'].append(error)
            batch['reference_ids']=[references[i]['id'] for i in sorted(references)]
            with INDEX_LOCK:write_json(path,batch)
        batch['status']='partial' if references and batch['errors'] else 'completed' if references else 'failed'
    finally:
        with INDEX_LOCK:
            ACTIVE_BATCHES.discard(batch_id.hex)
            write_json(path,batch)
    if not references:
        raise HTTPException(502, "JamJar couldn't connect to the generation service.")
    return {"references": [references[i] for i in sorted(references)], "errors": batch['errors'], "batch":batch}

def sound_path(sound_id):
    return ROOT / _row(sound_id)['path']

layer_service=LayerService(sound_path,_row)
app.include_router(router(sound_path,_row,layer_service))

from backend.combinations import router as combination_router
def register_combination(item):
    with INDEX_LOCK:
        if not any(x['id']==item['id'] for x in GENERATED):
            GENERATED.append(item)
            try:
                _save_generated()
            except OSError:
                GENERATED.pop()
                raise
app.include_router(combination_router(_row, _public_sound, register_combination,layer_service))

from backend.add_instrument import router as add_instrument_router
app.include_router(add_instrument_router(_row, _public_sound, register_combination, metadata, layer_service))
from backend.voice import router as voice_router
app.include_router(voice_router(_row,_public_sound,register_combination,metadata,layer_service))
from backend.reference_export import router as reference_export_router
app.include_router(reference_export_router(_row,layer_service))
