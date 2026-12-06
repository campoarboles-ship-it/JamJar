# Milestone 5 — Combine References

Implemented on 2026-12-05. Review at http://127.0.0.1:5173/ .

Select two or more saved Moodboard references and open Combine. Cached meaningful layers load immediately; missing layers receive a Demucs first pass automatically. Annotations suggest matching instruments using the existing local vocabulary. Background is suggested only for atmosphere/ambience/texture/background intent. Users can override all choices. Whole-mix SAM auditions are excluded to prevent duplicate content. No new separation model or quality-gate changes were made.

The three modes limit tempo changes to 5%, 15%, 25% and pitch movement to 0, 2, 4 semitones respectively. Librosa 0.11 estimates onset/beat tempo from each original mix (sparse stems alone were less reliable), and chroma/profile correlation estimates pitched-component keys. Drums provide the timing anchor; the first pitched component provides the harmonic anchor. Half/double tempo equivalence is considered. First tracked beats are cropped to a shared start, then sources are stretched with Librosa's phase vocoder and conservatively pitch shifted when key confidence passes 0.6. These are beat estimates, not confirmed downbeats. Large mismatches are left unchanged and reported in preview metadata/UI.

Rendering uses the common duration, stereo 44.1 kHz PCM16 WAV, modest RMS gain balancing (maximum boost 2×), short edge fades and a shared peak scale capped at 0.95. Aligned ingredients are retained as float WAVs and reused directly as the new creation's Music Layers. Existing source and stem files remain unchanged. Preview does not publish a reference; Save registers an idempotent new reference in the existing local catalog. Browser-local Moodboard membership persists across refresh. Saved combinations support annotations, Music Layers, and future combinations.

Cache keys contain source component hashes/IDs, mode, annotation snapshots and processing version. Lightweight lineage records parents, components, original annotations, timestamps and per-component transformations. Analysis caches use audio checksums. New runtime dependencies are isolated in `backend/.combine-venv`; existing model environments remain unchanged.

## Real audio evidence

Main example: guitar from `generated_f26ab518ef63` + drums from `generated_4858e3ff2833` (the two Milestone 3 references). Preview: `data/combinations/9dc13b775f8717cc4bdd9b1d/mix.wav`; detailed metadata in the adjacent `result.json`.

- Guitar source: estimated 117.45 BPM; component estimated A-flat major, confidence 0.739.
- Drum source: estimated 123.05 BPM. Drum key estimate is ignored for harmonic adjustment.
- Guitar tempo ratio 1.047619 (+4.76% speed), pitch unchanged. Only one pitched part is present.
- First beats: 0.5341 s; guitar crop after stretching 0.5098 s, drums crop 0.5341 s.
- Output: 13.8084 s, stereo 44.1 kHz PCM16; peak <=0.95.
- Analysis wall time 2.91 s, alignment 7.58 s, rendering 0.022 s, total runner 10.52 s. Analysis metadata also retains uncached tempo/harmonic measurements; cached reads do not rerun those analyses.
- A controlled C-major/D-major fixture verifies a real -2 semitone shift, stereo rendering and peak protection. It is a DSP test, not a generated music result.
- An earlier exploratory existing-cache combination (guitar with another jazz reference's drums) exceeded the tempo tolerance; the warning path preserved the tempo instead of overstretching it.

Usage: zero Stability calls, one required new Demucs run for the second Milestone 3 reference, zero SAM runs. No new models. Existing model outputs were reused otherwise.

## Checks and limitations

Backend integration verifies actual rendering, annotations, cache reuse, source hashes, preview WAV retrieval, save and reusable exact Music Layers. Controlled DSP test verifies pitch adjustment. Browser test covers selection overrides, playback progress, saving, refresh and opening layers. Frontend production build is required before handoff.

Final checks passed: TypeScript/Vite build; backend Milestone 4 + 5 integration tests (2); controlled DSP test (1); Playwright browser suite (4). The initial browser test setup had a localStorage hydration race, fixed by waiting for hydration before seeding test state. No production behavior was mocked in the combination journey. The older discovery navigation test stubs layer preparation to avoid unnecessary model runs on unrelated fixtures.

Files: added `backend/combinations.py`, `backend/combine_runner.py`, `backend/combine-requirements.txt`, `backend/test_milestone5.py`, `backend/test_combine_audio.py`, `frontend/src/Combine.tsx`, `frontend/src/combine.css`, `frontend/tests/combine.spec.ts`; updated `backend/app.py`, `backend/layers.py`, `frontend/src/main.tsx`, `frontend/tests/discovery.spec.ts`, `.gitignore`, and project documentation.

Human listening is still needed to judge musical plausibility and artifacts. Short clips and sparse arrangements can produce incorrect tempo/key estimates; key transposition cannot align chord progressions or melodies. Residual bleed remains possible and is explicitly retained as residual metadata. Excluding whole-mix auditions and not preselecting background avoids inexpensive sources of duplication; no claim of improved separation purity is made. Latency, separation quality, configurable generation counts/durations, Voice, Add Instrument and export remain future roadmap tasks.
