# Milestone 4 — Music Layers

Implemented short additive inspiration chips, neutral IDEA card labels, counts 2/5/10/20 and a shared two-worker generation pool. Mock latency tests confirm a maximum of two concurrent requests and preserved partial successes. Independent requests reuse the existing Stable Audio adapter; its polling and backoff remain unchanged. Provider rate documentation reviewed: https://platform.stability.ai/docs/api-reference/ (150 requests/10 seconds). No live Stability calls were made by this milestone verification.

Music Layers opens from saved references. Standard separation invokes the existing Demucs runner in its existing environment. SAM uses the installed Base FP16 MLX model and proven 16-step midpoint/chunked settings; `JAMJAR_SAM_MODEL=small` selects the existing faster fallback. Offline environment flags prevent downloads. One local model process runs at a time. API requests run in FastAPI's thread pool; no durable job queue is introduced.

Outputs and manifests: `data/separated/{reference_id}/{checksum-derived-run-id}/`. Manifests retain source checksum, model, prompt, operation, output checksums, waveforms, timing and memory. Cache keys include source checksum/model/normalized prompt. WAVs are never overwritten. Cached requests and all eight media routes passed with subprocess execution explicitly forbidden by a test mock.

Verification source: `data/generated_audio/generated_f26ab518ef63.wav`. Exactly one Demucs inference and one SAM Base inference (`acoustic guitar`). An initial SAM adapter import failed before model loading; validation was changed to existing FFmpeg without installing dependencies.

| Operation | Time | Peak process RSS | Result |
|---|---:|---:|---|
| Demucs inference | 5.73 s | 1.58 GiB | Six 15-second stereo 44.1 kHz float WAVs |
| Demucs total adapter | 9.38 s | 1.58 GiB | Validated manifest |
| SAM Base total adapter | 26.55 s | 1.57 GiB | Target/residual, 15-second mono 48 kHz WAVs |

SAM peak Metal allocation: 5,892,816,541 bytes (overlaps process RSS; do not add). Original checksum unchanged. Demucs reconstruction: zero sample lag in both channels, correlation 0.9843, SNR 14.81 dB. RMS below -45 dB relative to original is hidden; vocals measured -57.1 dB. Show all reveals them without deleting files.

Web Audio decodes each WAV into the same AudioContext, schedules all BufferSource nodes at the same start time and offset, and changes GainNodes for volume/mute/solo/removal without restarting. Pause/seek recreate sources at a shared offset. Original-preview playback stops the layer mix. Custom target and residual start muted to avoid doubling the source; solo auditions them. Reset restores defaults; removal is reversible per layer.

Limitations: mix settings are session-only, no saved layer versions or export. Custom extraction can bleed and is not guaranteed to contain the requested instrument. Timing/control tests establish scheduling and functioning media, not subjective audio quality. Listening approval remains with the user. Generation batches return when complete; no streaming or crash recovery. Run one local uvicorn worker. Stop after Milestone 4.

Verification commands: `npm --prefix frontend run build` passed; `backend/.venv/bin/python -m unittest backend.test_milestone4 -v` passed for all count options, bounded concurrency, uniqueness and partial failure. Chrome Playwright tests passed for Discovery annotations/save/reload, Moodboard remove/select, additive chips, neutral cards, silent-stem hiding, shared layer scheduling, no restart on mute/solo, volume, remove/restore/reset and cached custom extraction audition. Browser tests run using installed Chrome with permission to launch outside the restricted sandbox. Two existing test locators were corrected for nested text and changing checkbox labels.
