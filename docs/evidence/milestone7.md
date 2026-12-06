# Milestone 7 — compatibility review and harmonic control

Implemented continuation of M6, preserving audio and existing selectors, auditions, modes, offsets, region controls, saved lineage and reusable aligned ingredients. No paid requests, new models, separation runs or dependencies.

## Delivery

Combine first performs a compatibility check without rendering. “What will change?” exposes warnings and requires an explicit Render conservative preview action. Recipe changes invalidate this review and the previous preview. The report records estimates versus corrected BPM/key/mode, half/double alternatives, timing/harmonic leaders, duration differences, source groups, percussive/pitched/residual classification, quiet-layer flags and uncertainty. Beat confidence is unverified and downbeat/phrase confidence is unknown; there is no unsupported downbeat detector or purity score.

Key/mode corrections and Preserve original pitch are added under Advanced alignment. Correction is user evidence, not a newly measured certainty. Pitch remains bounded by the existing mode, is suppressed for uncertain or differing modes, and respects source grouping. Missing beat evidence suppresses automatic tempo stretching unless the user supplies BPM. Existing overlap-add stretching, edge fades, source-coherent offsets and four-beat-group region trimming remain; no new timing algorithm was justified by listening evidence. The latter still assumes four beats and is not proof of phrase structure.

Complete requested settings, applied transforms, unresolved warnings and compatibility are cached/saved with version-4 recipes. Key corrections join the same draft fingerprint as selection, mode, timing and region settings; stale results cannot be saved as current. Failed analysis/render keeps the draft and original audio. Advanced controls now explain BPM, key, leaders and offsets. Prior explicit suggestions, user overrides, original/ingredient/background auditions and reset actions remain.

## Evaluation and failure classification

Sources: the same two rock references `generated_a8b0128c9932` / `generated_a5ffa198794d`; jazz `generated_2e63877f7592` plus original `jazz` fixture. Details and every per-component BPM, key, crop, ratio, gain, pitch, warnings and hashes are in [report.json](../../data/milestone7/report.json). [Before/after listening page](../../data/milestone7/listen.html). Before uses the frozen M6 runner; after uses M7 with no manual corrections. Sources remain byte-identical.

| Case | Main unresolved causes / evidence |
| --- | --- |
| Rock guitar + drums | Both estimated 129.2 BPM; first tracked beats differ by about one beat. Phrase/downbeat placement and groove remain unverified. No pitch transformation explains the mismatch. |
| Rock guitar + bass | Uncertain harmonic estimate prevents transposition. Separate bass/guitar selection is preserved. Chord incompatibility remains plausible, not proven. |
| Rock guitar + guitar | Different source performances and estimated tonal content; matching genre cannot resolve melody/phrase interaction. Frame-chroma cosine about .593 is only a proxy. |
| Rock multiple instruments | Same-source timing/gain/pitched relationships retained. No new independent stem shift; multiple performances may still conflict. |
| Rock uncertain-key bass + guitar | Uncertain pitch remains unchanged. Key correction is available rather than forced automatic transposition. |
| Jazz guitar + background | Known mixed residual content; extraction bleed and source harmony both remain possible causes. This is not a clean saxophone benchmark. |
| Cross-genre rock guitar + jazz drums | Approximately .909× guitar tempo; rhythm style and attack artifacts still require listening. Global tempo adjustment does not establish compatible groove. |

The residual and uncertain-key cases cover those required conditions alongside the genre pairings. All default before/after waveforms produce identical measured onset correlation, chroma similarity, RMS, crest factor and peak. Peaks remain below 1 (about .95 maximum). Thus no audible improvement, worsened artifacts, improved timing accuracy, instrument audibility or convincing fit is claimed from these measurements. Human listening verdicts remain pending. Source incompatibility versus alignment cannot be conclusively separated by these proxies; classifications above are evidence-based hypotheses. The new controls enable correction, but no invented “correct” offset/key was imposed on the user's recordings.

## Validation

- TypeScript/Vite build passed.
- Four backend tests passed: actual mix/cache/save/source integrity, selection parsing, shared transforms, compatibility uncertainty/half-time/key corrections.
- All four existing browser journeys passed after adding pre-render review. Focused key-correction persistence check also run; browser checks retain stale-preview prevention, annotation overrides, audio switching, saved recipe reopening and layer controls.
- Comparison script reused existing stems, rendered seven pairs and verified source hashes. No model calls.

Files: `backend/compatibility.py`, `backend/combinations.py`, `backend/combine_runner.py`, frozen `backend/combine_baseline_v6.py`, `backend/evaluate_milestone7.py`, `backend/test_milestone7.py`, `frontend/src/Combine.tsx`, `frontend/tests/combine.spec.ts`, planning docs; ignored local artifacts under `data/milestone7/`.

Status: compatibility and correction workflow delivered; **musical-quality acceptance remains open**. Beat confidence, chroma ambiguity and separation purity are explicitly uncalibrated. No claim of solved downbeats, chord progressions or universally improved combinations. Voice, Add Instrument, Export and production infrastructure remain excluded.
