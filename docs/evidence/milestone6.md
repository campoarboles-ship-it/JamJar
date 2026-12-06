# Milestone 6 — combination refinement

Implemented against the existing rock references `generated_a8b0128c9932` and `generated_a5ffa198794d`. Original audio and cached stems are unchanged. Zero paid requests, zero new Demucs/SAM runs, zero new dependencies/models. The existing local Librosa/FFmpeg environment renders comparisons only.

## Findings before changes

Both rock mixes estimated 129.199 BPM, yet the first tracked beats were 0.5341 and 0.0697 seconds. Their difference is approximately one beat, so BPM matching does not establish downbeat or phrase alignment. The cached rock-only guitar/bass result retained uncertain harmony. Other user-created caches included jazz/piano/background references despite similar generic titles. The vocabulary recognized the guitar inside “bass guitar” and failed to interpret “base guitar” as bass. These were separate selection and musical-alignment issues.

In the rock six-stem caches, piano/vocals/background were roughly -55 to -60 dB relative to the mix. The tested rock guitar/drums/bass combinations did not use those residuals; residual leakage alone cannot explain their mismatch. Bleed within the meaningful stems remains possible and has not been perceptually quantified. No model purification claim is made.

## Delivered behavior

- Bass/base guitar normalization prevents ordinary-guitar suggestions. Multiple favourites and straightforward exclusions are supported. Suggestions show their reason and never replace existing manual choices. All cached non-audition layers remain selectable, including clearly labelled quiet estimates; quiet layers are not suggested. Missing requested instruments and failed extractions are reported without substitution.
- Each ingredient and original has an audition player; residual/background is auditionable where available. Playback switches stop competing native players. Reference suffixes distinguish similarly titled sources.
- Users choose timing/harmony leaders, override BPM, choose half/double time, adjust per-reference start offset (-2 to +2 seconds), and choose a 3–15-second preview region with loop playback. Rebuild applies changes; prior audio stays explicitly outdated and cannot be saved as the current recipe.
- Keep close / Balanced / Creative retain 5/15/25% tempo and 0/2/4-semitone bounds. Exact BPM interpretation corrections disable automatic half/double reinterpretation. The UI explains that larger bounds are not inherently better, and reports when successive modes yield identical applied transformations.
- Per-reference timing, pitch-class analysis and gain preserve relationships between its selected stems. Unlike M5, bass and guitar from one reference cannot independently receive inconsistent key shifts. Drums are not pitch-shifted. Different major/minor estimates or correlation below 0.7 suppress pitch changes; this is a conservative heuristic, not a calibrated semantic confidence.
- FFmpeg `atempo` overlap-add replaces phase-vocoder tempo stretching, targeting attack-heavy material; pitch shifting still uses Librosa. No stretching is applied when the requested ratio is effectively one. Artifact superiority remains a listening question.
- Rendering ends on a whole four-beat group when at least two groups fit. This is an explicit meter assumption, not verified phrase segmentation. The user can choose the starting region and offset; no automatic chord progression or downbeat detector is claimed.
- Combine drafts, manual selections, preview fingerprint and Music Layers controls persist locally between screens/reloads. Reset recipe and Reset mix are explicit. Saved creations record requested recipe and applied components/anchors/gains/warnings and reopen with their aligned ingredients. Combination naming is supported at save time.
- Preview shows ingredients, parent identifiers, adaptation, leaders, tempo ratio, pitch shift, crop, gain and specific unresolved warnings. Buttons and text contrast were strengthened within the existing brand. Preview lives inside Combine; the misleading Preview—Soon navigation is removed. The two-idea option now explicitly says it uses credits. Mixed references have local-mix provenance rather than a generation claim.

## Before/after evaluation

Open [the listening comparison](../../data/milestone6/listen.html) for five labelled A/B pairs. Machine-readable recipes, metrics and immutable source hashes: [report.json](../../data/milestone6/report.json). The original M5 runner is frozen in `backend/combine_baseline_v5.py`; rerunning `backend/.combine-venv/bin/python -m backend.evaluate_milestone6` reuses existing rendered comparisons.

| Pair | Onset correlation before → after | Frame chroma cosine before → after | Interpretation |
| --- | --- | --- | --- |
| Rock guitar + drums | .041 → .043 | .664 → .666 | Essentially unchanged; same tempo and beat crops. No automatic musical-fit improvement established. |
| Rock guitar + bass | -.080 → -.084 | .603 → .600 | Uncertain harmony remains unresolved; manual offsets/leader choice are available. |
| Rock multiple instruments | .106 → .093 | .644 → .647 | M5 shifted one guitar -2 semitones independently of its source bass; M6 preserves both pitches. This removes an inconsistent transformation, not a guarantee of chord compatibility. |
| Jazz guitar + background | .039 → .022 | .428 → .440 | Residual is mixed content. Rhythm and major/minor warnings remain; no clean instrument identification is claimed. |
| Rock guitar + jazz drums | .091 → .074 | .639 → .656 | Guitar slowed to .909× in both. M6 changes the stretching algorithm; listening must assess attack quality. |

These are crude signal proxies: different rhythmic roles need not correlate, and chroma overlap does not establish chord correctness. Cross-genre onset correlation declined while chroma overlap rose; neither proves an audible improvement. Chord-aware compatibility was investigated with framewise chroma comparisons, not implemented as a chord progression solver. Downbeat alignment remains unverified. No direct subjective listening rating was performed.

Rock comparison duration is 13.003 s after whole-group trimming versus 14.466 s before. All outputs are valid stereo 44.1 kHz WAVs with peaks below 1 (peak protection near .95). Rock multiple RMS changes .161 → .138 with shared source gain; cross-genre RMS .070 → .083. Level differences should be considered during A/B listening. After-render processing ranged about .04–.11 s with cached analyses for these short examples; first-run analysis/JIT time is not represented by those numbers. An initial quiet jazz-bass comparison remains in `data/milestone6/jazz/` but was replaced in the listening set by meaningful background audio, without deleting any files.

## Verification

- Production TypeScript/Vite build passed.
- Backend suggestion tests cover bass/base guitar, multiple favourites and exclusions. Benchmark integrity test checks source hashes, shared source timing/gain and no clipping.
- Existing backend real-combination integration passes: cache, preview, save, original hashes and reusable aligned layers.
- Controlled C/D harmony test passes an actual -2 semitone shift and valid protected rendering.
- All four Playwright journeys passed. Extended Combine test verifies suggestions remain manually deselected across navigation, stale mode changes disable saving, restored recipe permits saving, audition stops preview, refresh retains new references, and layer mute persists on reopening. The final focused Combine rerun also passed.

Remaining limitation: the requested rock pairing is not demonstrated to be musically convincing automatically. The app now gives truthful diagnostics and practical correction controls rather than implying Balanced or Creative resolves it. Human review of the supplied A/B files remains essential. Voice, Add Instrument and Export are untouched.

Files changed: `backend/instruments.py`, `backend/combinations.py`, `backend/combine_runner.py`; added frozen baseline, evaluation script and `backend/test_milestone6.py`; `frontend/src/Combine.tsx`, `MusicLayers.tsx`, `main.tsx`, `combine.css`, and `frontend/tests/combine.spec.ts`; milestone documentation. Local comparison audio/HTML is stored under ignored `data/milestone6/`.
