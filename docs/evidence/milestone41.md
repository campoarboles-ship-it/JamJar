# JamJar Milestone 4.1 evidence

Date: 2026-12-05. This refinement used the existing 15-second jazz fixture at `experiments/open_vocab/input/generated_jazz_trio.wav`. No Stability Audio requests and no model downloads were made.

The new flow is incremental: opening Music Layers loads cached layers, runs a keyed Demucs first pass when needed, then parses the original generation prompt before the later annotation. Explicit instrument mentions are normalized through `backend/instruments.py`; meaningful Demucs categories are removed from the candidate list. `other` is shown as `Background / Other`, not as a detected instrument. At most two SAM Base candidates are attempted. Each attempt records source hash, prompt, model, input asset, timings and a signal-only quality result. Accepted target/residual pairs replace the current background composition; rejected pairs remain on disk as non-promoted history and the background stays active.

The jazz prompt explicitly mentioned tenor saxophone and flute. Demucs was run once for this reference and produced the standard six files under `data/separated/jazz/c80c30c69cd7a07b1574_38e5bcd3/`. The first usable standard-layer response took 8.42 seconds (the run itself was cached by the adapter only on later opens). SAM Base then searched the Demucs residual for `tenor saxophone` in 26.09 seconds and `flute` in 25.48 seconds. Both were rejected by the quality gate as duplicate-like residual searches with no meaningful remainder; neither was surfaced as a falsely confident instrument layer. Total first analysis completed in 60.69 seconds. The source checksum remained unchanged.

The prior generated reference `generated_f26ab518ef63` also passed the cached reopen path. Its existing acoustic-guitar SAM output remains an audition, preserving compatibility with the earlier manual extraction test. Browser playback, synchronized transport, mute/solo/volume/remove/restore/reset and manual extraction cache behavior remained green.

Checks run:

- `backend/.venv/bin/python -m unittest backend.test_milestone4 backend.test_milestone41 -v` — passed (the NumPy-only quality test is intentionally skipped in the API environment).
- `experiments/sam_audio/.venv/bin/python -m unittest backend.test_milestone41 -v` — passed, including the quality-gate fixture.
- `npm run build` in `frontend` — passed.
- `npx playwright test --workers=1` — 3 passed.
- API smoke checks for source prompt metadata and cached automatic analysis — passed.

This milestone does not prove semantic instrument identity. The quality gate rejects obvious failures; a user must still audition accepted custom layers. Automatic work is synchronous and local, capped at two SAM attempts, and does not yet provide durable job recovery or version saving.
