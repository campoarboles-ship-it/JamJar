# JamJar — proposed implementation milestones

## Musical-fit milestone

- [x] Compare the saved text-only candidate with a real conditioned voice result. Preserve both and keep the conditioned mix out of Music Layers.
- [x] Re-render four archived recipes under the prior and current paths. Flag large tempo conflicts, broad SAM audio and competing drum choices, and offer a short one-pass comparison.
- [x] Verify the coordinated prompt strategy with two approved calls per arm. Keep it opt-in until more listening establishes its musical benefit.
- [x] Verify original WAV and multi-reference ZIP downloads, cached layer provenance and preserved combination exports.
- [x] Review the brand refresh and cold-load colours in desktop and narrow Chrome.
- [x] Reproduce the reported negligible SAM target, test one alternate prompt on the exact input, and retain the remainder as mixed audio. Validate the generic failure and positive split fixtures.
- [ ] Listen to the real batch and voice comparisons to assess isolation, phrasing and musical coherence. Import the example ZIP into Ableton Live.

See the [musical-fit evidence](docs/evidence/jamjar-musical-fit.md).

## One-click SAM layers, accompaniment audition and WAV export

- [x] Add and reload all three exact SAM audio choices across two cached jazz tracks. Verify source overlap replacement, undo, rename, shared playback and Combine availability.
- [x] Reproduce both start orders before changing transport. Preserve position on Resume, and verify the current levels and offset in a local audition render.
- [x] Keep new Add Instrument requests text-only. Preserve archived transformations and saved instrument lineage.
- [x] Verify common-zero, same-length WAV export and aligned re-import through the local audio checker.
- [x] Recheck cold launch and reload colours in desktop and narrow Chrome.
- [ ] Judge musical fit by listening to the saved voice and soundtrack examples. Validate the updated prompt with the provider only after a specific call approval.
- [ ] Rehearse the aligned export in Ableton Live.

See the [audition and export evidence](docs/evidence/jamjar-audition-export.md).

## Layer workflow milestone

- [x] Review and promote cached SAM candidates across instruments, with synchronized comparison, retained signal decisions and undo.
- [x] Compare the approved text-only accompaniment in context and verify the separate acceptance path with an independent test signal.
- [x] Carry typed counts and durations through batch history and combination lineage.
- [x] Record, upload and save local voice notes and audition them in Combine.
- [x] Check desktop and mobile first-paint styling, including the new voice and instrument controls.
- [ ] Listen to judge the real accompaniment’s isolation, alignment and fit. Verify fractional duration against the live provider in a future approved batch.

See the [layer workflow evidence](docs/evidence/jamjar-layer-workflow.md).

## Application completion

- [x] Verify the pre-milestone branch and preserve the live library while testing isolated copies.
- [x] Publish and play a real SAM saxophone layer with a matched replacement residual. Preserve specific rejected searches and their audio.
- [x] Measure cold and warm SAM. Use a resident process with explicit per-request noise and a versioned cache.
- [x] Check form contrast and first-frame draft state in desktop and mobile Chrome. The reported intermittent transition remains unreproduced.
- [x] Verify two live Add Instrument requests and separate preview save/discard. Verify failure and retry with a mock provider.
- [x] Verify batch-scoped progressive responses, shared catalog and existing recipe and duration behaviour.
- [ ] Listen to the known fixture, failed Jazz extraction and two generated mixes to assess subjective musical fit.
- [ ] Establish a viable, synchronized independent accompaniment before enabling layer overlays.

See the [completion acceptance checklist](docs/evidence/jamjar-completion.md).

## Application repair

- [x] Verify and preserve the uploaded baseline. Run regressions with copied catalog data.
- [x] Document the archived rejected saxophone searches and retain A/B audio comparisons.
- [x] Verify shared Music Layers and Combine discovery, cache fencing and atomic residual changes.
- [x] Benchmark resident SAM. Retain the fresh process because the repeated warm output changed.
- [x] Verify palette, batch labels, extraction details and responsive layouts in Chrome.
- [x] Implement the consent, request, preview, discard and separate-save paths for transformed mixes.
- [ ] Confirm instrument identity and musical quality by listening to the archived separation and the generated accompaniment comparison.
- [ ] Enable independent Add Instrument layers only after proving source preservation and musical fit. The text-only feasibility output differed in estimated tempo.
- [ ] Confirm musical compatibility across coordinated batches and the existing rock/jazz combinations. No new batch was generated in this repair.

See the [acceptance checklist and measured results](docs/evidence/jamjar-repair.md).


## Milestone 10

One background Demucs and SAM discovery pipeline serves Music Layers and Combine. Generation batches persist independently. The approved Add Instrument pilot is available locally as a transformed mix for comparison. Live accompaniment isolation and listening acceptance remain open. See [Milestone 10 evidence](docs/evidence/milestone10.md).

## Milestone 9

Implemented period-preserving crossfades, applied recipe and compatibility review, duration inheritance, transparent logo and provenance corrections. Listening acceptance remains pending. See [Milestone 9 evidence](docs/evidence/milestone9.md).

## Milestone 8

Shared catalog, save-time local preparation, synchronized audition with independent ingredient delays, and user-selected repeat regions implemented. Cached audio and offline provider feasibility reviewed. Musical-quality acceptance remains open for listening. See [Milestone 8 evidence](docs/evidence/milestone8.md).

## Milestone 7

Compatibility-before-render review, manual key/mode correction, preserve-pitch, progressive disclosure and versioned complete recipes implemented. Existing draft/preview guarantees retained. Seven before/after cases show unchanged default audio; musical-quality acceptance remains pending human listening. See [evidence](docs/evidence/milestone7.md). No paid/model calls or unrelated milestones.

## Milestone 6 — combination reliability and correction

Implemented bass-aware suggestions, audition, manual timing/harmony leaders, BPM/half-time corrections, offsets/regions, conservative source-coherent alignment, stale-preview save protection, recipe and layer-control persistence, names and provenance fixes. See [evidence and listening comparisons](docs/evidence/milestone6.md). Tests/build pass; automatic musical fit on the rock pairing remains unproven and requires listening/manual adjustment. Zero paid/model runs. Stop before Voice, Add Instrument and Export.

## Milestone 5 — Combine References

Implemented selected-layer combination, annotation suggestions, automatic missing-layer preparation, bounded local tempo/pitch/beat alignment, preview, save, reusable aligned Music Layers and lineage/cache metadata. Evidence and limitations: [Milestone 5](docs/evidence/milestone5.md). Human musical-quality review remains required; do not begin Voice, Add Instrument or export. Continue inexpensive bleed reduction and latency improvements in later milestones.

## Milestone 4.1 — Intelligent automatic Music Layers (2026-12-05)

- [x] Opening Music Layers automatically starts cached/keyed Demucs analysis and exposes useful standard layers without an instrument checklist.
- [x] Treat Demucs `other` as unresolved `Background / Other`, preserving immutable originals and derived lineage metadata.
- [x] Parse generation prompts first and annotations second with a deterministic vocabulary; skip candidates already represented by meaningful Demucs stems.
- [x] Bound automatic SAM Base work to two candidates, search the evolving residual, cache exact source/prompt/model runs, and keep manual extraction as a fallback.
- [x] Apply signal-only quality gates and retain rejected targets/residuals without promoting them to the active composition.
- [x] Preserve synchronized Web Audio playback and compatibility with the prior manual extraction cache.

Evidence: [Milestone 4.1](docs/evidence/milestone41.md). The existing jazz fixture required one new Demucs pass and two SAM Base attempts; both candidates were rejected as duplicate-like residual searches. No Stability API requests or model downloads were made.

## Milestone 4 delivery — 2026-12-05

Music Layers, Demucs and SAM Base integration implemented; generation accepts 2/5/10/20 with two concurrent requests, and inspiration phrases append without duplication. Evidence, timings, usage counts and limitations: [Milestone 4](docs/evidence/milestone4.md). Verification uses existing audio only. No combination or later feature work is authorized.

**Current brand and Milestone 3:** JamJar — "unseal your sound." Official logo: `frontend/public/brand/jamjar-logo.png`. Creative Brief → real Stable Audio generation → Sound Discovery → Moodboard is functional locally; demo mode remains available at `/?demo=1`.

## Latest delivery — application Milestone 2

JamJar refinement verified: TypeScript/Vite production build passed; the existing browser evidence covers Creative Brief initial landing, empty-prompt guard, prompt/count state handoff, explicit demo disclosure, playback/pause/switching, mobile layout and navigation. Official logo copied byte-for-byte (SHA-256 6e20272cef7a1f0d78af88516a4c6554f76c1d33c106a8605cfd539175fff254). M2 adds annotation editing, idempotent saves, Moodboard removal, multi-selection and browser-local persistence without changing fixture audio.

### Milestone 2 — Discovery → Moodboard (2026-12-05)

- [x] Added editable per-sound annotations in Discovery and Moodboard with one shared React state source.
- [x] Added idempotent Save to Moodboard / Saved state, remove, empty state, multi-selection and a clear Combine-selected placeholder.
- [x] Added localStorage persistence for saved IDs, annotations, selected IDs and the current creative brief/count; original fixture audio remains unchanged.
- [x] Retained one shared audio element for play/pause, seeking, progress and switching between cards.
- [x] Added navigation and state handoff coverage for Creative Brief → Discovery → Moodboard.

Evidence: `npm --prefix frontend run build` passed. Manual browser verification through the local app confirmed annotation editing, saving references, Moodboard rendering, selection count and fixture playback. The Playwright suite could not launch macOS Chrome in this restricted execution environment because Chrome Crashpad access was denied; this is an environment limitation, not an application assertion failure. No backend, model or paid API changes were made. Persistence is intentionally browser-local until a later SQLite milestone.

### Milestone 3 — Real Stable Audio generation (2026-12-05)

- [x] Reused `experiments/test_generation.py` authentication, Stable Audio submission/polling, bounded timeout handling and WAV validation through `generate_audio_file`.
- [x] Added `POST /api/generate`, capped at count 2 for the hackathon run, with server-only credentials and generic browser-safe errors.
- [x] Added immutable local generated-audio storage under `data/generated_audio/` with a JSON metadata index; existing fixtures are unchanged.
- [x] Connected Creative Brief loading/retry states and generated-reference rendering to the existing player, annotations and Moodboard state.
- [x] Preserved a clearly labelled `/?demo=1` fixture-only mode for offline rehearsal and automated UI tests.

Live verification made one backend request containing exactly two Stability submissions (no additional generation requests). Both references succeeded: `generated_f26ab518ef63.wav` in 14.498 s and `generated_4858e3ff2833.wav` in 12.950 s. Both are 15.000-second, 44.1 kHz, stereo PCM WAVs and passed FFprobe/FFmpeg validation. Manual browser verification covered generated Discovery playback, annotation, Moodboard save and refresh persistence. Mocked endpoint checks passed for fixture catalog, count cap, two-reference response and failure-safe behavior. Playwright remains blocked by the host's macOS Chrome Crashpad permission. No key-shaped strings were found in the frontend build or generated metadata.

Implemented the React/TypeScript/Vite/Tailwind discovery shell and FastAPI allowlisted fixture API. Three real existing WAVs, waveform peaks, single-preview playback, pause/seek/progress, responsive navigation, annotations, Moodboard save/remove/multi-select and honest future-feature pages. TypeScript/Vite production build and API catalog/range/unknown-ID checks passed. Previous planning/experiment statuses below are historical.

**Status:** product specification and architecture approved; Milestones 1–2 implemented as a local hackathon demo. Later integrations remain gated by review.  
**Date:** 2026-12-05. Original product milestones remain below as the forward plan and historical evidence.

The milestones follow the full product workflow. A working early demonstration is not completion of the product. Every milestone must include tests and evidence before the next dependent milestone is considered complete.

## Planning deliverable

- [x] Create AGENTS.md, PRODUCT_SPEC.md, TASKS.md, README.md, and ARCHITECTURE.md.
- [x] Record the requested stack, visual direction, preservation rules, and nine workflows.
- [x] Propose implementation order, acceptance criteria, architecture, and capability gates before coding.
- [x] Record approval of product specification/architecture and authorization for Stable Audio experiments only (2026-12-05).

## Hackathon sequencing override — 2026-12-05

The user approved the specification and architecture, renamed the app **JamJar**, and deferred the logo. Preserve the full product scope. Begin M1 audio experiments now; final screen/brand work does not block audio feasibility. Defer advanced job recovery, concurrency protection, database revisions, crash reconciliation services, automated backups, and associated infrastructure acceptance checks until core audio functions work. The original milestone descriptions below retain those items as later hardening; they are not current experiment prerequisites. No frontend/database/FastAPI/job service work is authorized now.

### Stable Audio 3 integration experiment

- [x] Read AGENTS.md, PRODUCT_SPEC.md, ARCHITECTURE.md, and TASKS.md.
- [x] Inspect macOS/Python/dependencies; create `.venv` and install minimal HTTP dependencies.
- [x] Verify official authentication, text-to-audio parameters, duration range, pricing, and async retrieval documentation.
- [x] Prepare `experiments/test_generation.py`, two 15-second WAV requests, bounded polling/retries, safe metadata reports, and retrieval-only resume.
- [x] Offline validation: 15 tests passed, no-network request preview passed, and `pip check` passed (2026-12-05).
- [ ] Receive approval for two chargeable generations (16 credits / US$0.16 at verified pricing).
- [ ] Submit actual requests, retain real response metadata, and record elapsed generation times/errors.
- [ ] Save and decode-validate two actual playable WAV files; listen and assess prompts/BPM/key.

**Live execution attempt (2026-12-05):** The approved command submitted Sound 1 once. Stable Audio returned HTTP 401 (`unauthorized`; `authorization: invalid or missing header value`) in 0.242 seconds, with request ID `d348b2a97a00cc978499342ddf09d6da`. The script stopped without retrying or submitting Sound 2. Report: `experiments/outputs/20261205T160404Z_acfb31f1/report.json`. No WAV files were created, so playability, generation duration, musical quality, and actual credits remain unverified. Sound 2 is recorded as `not_submitted`. Do not rerun until the environment's API key is corrected and a new explicit charge approval is obtained.

**Successful live execution (2026-12-05):** After loading the corrected project-root `.env`, the two approved generation requests succeeded, with no additional generation requests. Sound 1 report `experiments/outputs/20261205T161254Z_05500f65/report.json`; WAV `sound_1_35ce2da4.wav`; end-to-end submission-to-completion time 13.513 seconds. Sound 2 report `experiments/outputs/20261205T161321Z_15160f12/report.json`; WAV `sound_2_a7546e50.wav`; end-to-end time 12.890 seconds. Both decode as 15.000-second, 44.1 kHz, stereo PCM WAV files; FFprobe and FFmpeg decode validation passed. Poll sequence for each was 202 (accepted), 202 (in progress), 200 (audio returned). No API errors occurred. Actual listening assessment, BPM/key fidelity, and musical quality remain to be reviewed manually; the script does not claim those from decoding alone.

**Authentication diagnosis (2026-12-05, no API calls):** The script reads `os.environ.get("STABILITY_API_KEY", "").strip()`, then constructs exactly one `Authorization` value as `Bearer ` plus that string. A prepared request inspection found no quotes, CR/LF, internal whitespace, duplicated `Bearer`/`sk-` prefix, or formatting defect. The key visible to this Codex execution environment is 19 characters, has no `sk-` prefix, and matches a placeholder shape; SHA-256 first 8: `59edbcde`. It therefore differs from the Terminal key described by the user (51 characters, `sk-`, no whitespace). The likely cause is an environment mismatch or placeholder value in the Codex process, not header construction or a provider rejection of a valid credential. Added a local key-format preflight that rejects this case before any future paid request. To compare locally without revealing the key, run: `python3 -c 'import hashlib,os; k=os.environ["STABILITY_API_KEY"]; print(len(k), k.startswith("sk-"), hashlib.sha256(k.encode()).hexdigest()[:8])'`. A matching fingerprint is required before retrying; no credential can be validated against Stability without a request, which remains intentionally deferred.

**Environment observed:** macOS 15.7.3 (24G419), arm64; Python 3.14.2 at `/Library/Frameworks/Python.framework/Versions/3.14/bin/python3`; FFmpeg/FFprobe 9.1 available. No venv was active initially. Global packages included requests 2.32.5 and NumPy 2.4.2; FastAPI, Demucs, and Librosa were not installed and were not added. `STABILITY_API_KEY` is present (presence check only; never printed).

**Isolated dependencies installed:** requests 2.32.5, certifi 2026.11.20, charset-normalizer 3.5.3, idna 3.21, urllib3 2.8.0. Initial sandboxed pip download failed DNS/network access; authorized dependency-only network escalation succeeded. No system packages changed.

**Checks actually run:** `.venv/bin/python -m unittest discover -s experiments -p 'test_generation_unit.py' -v` — 15 tests passed; `.venv/bin/python experiments/test_generation.py` — printed the exact requests without creating a network session/output directory; `.venv/bin/python -m pip check` — no broken requirements. Tests covered submission/polling errors, bounded retries, no automatic POST after uncertain failure, saved IDs, approval refusal, credential redaction, and actual FFmpeg decoding of a temporary synthetic silence fixture. This fixture is unit-test evidence only, never a generated music result. Documentation links/naming checked; no live output directory exists.

**Current result:** setup and code prepared; zero generation submissions, zero provider errors/metadata, no generation timing measurements, and no generated audio files yet. Live generation is blocked only by the user's requested charge-approval gate; account validity/credits and musical quality remain unverified. M1 remains incomplete. See [experiments/README.md](experiments/README.md) for source links, exact commands, and output layout.

**Open-vocabulary follow-up (2026-12-05):** AudioSep's ailia ONNX export completed one `synthesizer` extraction on the existing electronic clip. Target and residual are in `experiments/open_vocab/runs/electronic-synth/`, both 15.000 s mono PCM float WAV at 32 kHz. The target plus residual reconstructs the resampled source with zero numerical error. Inference took 1.702 s and total processing took 2.088 s on four CPU threads, with peak process RSS 2.68 GiB. The target correlated with Demucs drums 0.590, bass 0.548, and other 0.481. These correlations indicate substantial bleed and are not an instrument-purity score. The extraction is a credible open-vocabulary demonstration, but it is not ready to replace Demucs as a reliable MVP stem extractor. Human listening is still required. No Stability API request was made.

**Three-instrument AudioSep follow-up (2026-12-05):** One approved Stable Audio source was generated at `experiments/open_vocab/input/generated_jazz_trio.wav` and manually confirmed audible for tenor saxophone, flute, and acoustic guitar. AudioSep extracted each prompt into `experiments/open_vocab/runs/jazz_trio/{tenor_saxophone,flute,acoustic_guitar}/`, with a target and residual in each folder. All six files decoded as 15.000-second mono 32 kHz WAVs. Inference times were 1.693 s saxophone, 1.478 s flute, and 1.306 s guitar. Target RMS was −2.94 dB, −8.13 dB, and −2.18 dB relative to the source. Each target plus residual reconstructs the resampled source exactly. Built-in local classification recognized saxophone in the sax target (0.806), wind instrument in flute (0.736), and guitar/plucked string in guitar (0.870/0.879), but flute also scored saxophone and guitar, indicating bleed. Treat this as a credible custom extraction demo with audible cross-talk, not clean isolated stems.

**SAM Audio Small FP16 MLX follow-up (2026-12-05):** The public `mlx-community/sam-audio-small-fp16` conversion was reachable and downloaded with its T5-base encoder into the isolated `experiments/sam_audio/.venv` and model directories. The official gated `facebook/sam-audio-small` endpoint returned HTTP 401, so official checkpoint access is not confirmed. Downloaded model/cache footprint is approximately 1.95 GB, within the approved 3 GB cap. MLX 0.6.9 loaded the model on Apple Metal. Two extractions ran on the unchanged jazz-trio source using chunked decoding. Saxophone took 31.574 s and flute 14.054 s; peak process RSS was 2.69 GiB. Outputs are 15.000-second mono 48 kHz PCM WAVs in `experiments/sam_audio/runs/jazz_trio/{saxophone,flute}/`. The target plus residual is a model complement rather than an exact reconstruction: source-minus-sum RMSE was 0.071943 saxophone and 0.070979 flute. Compared with AudioSep, SAM target correlations were 0.744 saxophone and 0.702 flute, while correlation with the AudioSep guitar target was 0.078 and 0.032; AudioSep's corresponding target-to-guitar correlations were 0.481 and 0.352. This indicates materially reduced guitar bleed by this proxy, with lower target RMS for saxophone and an audible-quality listening check still required. Instrument identity, fine-grained bleed, and artifact ranking remain unverified by automated metrics. Existing Demucs and AudioSep code and outputs were not modified. The Small MLX route is feasible for a hackathon demo, but memory is high for a 24 GB unified-memory machine and the official gated checkpoint/license path still needs a separate access decision.

**SAM Small flute prompt tests (2026-12-05):** Results in `experiments/sam_audio/runs/flute_prompt_comparison/report.json`. Fixed seed 42; default 16 midpoint steps. Flute took 15.995 s, high-pitched flute melody 14.862 s, concert flute 14.608 s, breathy flute 14.736 s; flute/32 steps took 21.362 s. All ten WAVs fully decoded with finite 15-second signals; source and baseline hashes unchanged. Concert/breathy targets were near silent (RMS 0.0005). Remaining candidates correlated 0.921–0.952 with the unsuccessful baseline, so substantial improvement is unproven. Peak Metal allocation 4.59 GB; process RSS 1.91 GB (overlapping, do not add). Anchors and solver controls supported; reranking/span prediction not exposed. No reliable flute interval established, no anchor invented. Source flute amount and candidate quality require listening. Base checkpoint metadata is 2,516,063,272 bytes with reusable T5-base; no model download. Base performance is unmeasured. Prefer listening then cascade experiment over an immediate Base upgrade.

**Source flute presence check (2026-12-05):** Spectrogram and band-energy inspection of the original and SAM saxophone target/residual found the source dominated by frequencies below 500 Hz (81.5% of energy) with only 0.4% in the 3–6 kHz band. The SAM sax residual was 98.4% below 500 Hz and did not reveal a distinct higher-register line. It correlated 0.337 with the existing AudioSep flute estimate. Existing classifier evidence recognized a wind instrument in the AudioSep flute target (0.736) but also scored saxophone and guitar, so it is not proof. Evidence supports **likely absent or too faint to verify as a separate flute**, despite the prompt and prior manual impression. Use a flute-confirmed source before a Demucs-to-SAM cascade.

**Controlled CC0 SAM test (2026-12-05):** Real VCSL saxophone, VSCO 2 CE flute and Meta nylon guitar samples assembled into equal-RMS 15-second stems with retained originals, licences and hashes. Evidence: `experiments/sam_audio/runs/controlled_cc0/README.md`. Three offline extractions succeeded, all outputs decode. SI-SDR sax/flute/guitar: -0.14/2.50/5.17 dB; times 14.90/14.12/14.28 s; peak Metal allocation 4.59 GB. Strong wind-to-wind contamination despite known flute presence. Guitar performs best but remains imperfect. Manual listening and natural-performance generalization remain open. A controlled Base comparison is justified if further separation work is prioritized; no Base downloaded.

**SAM Base FP16 MLX comparison (2026-12-05):** Downloaded the public Base MLX conversion (about 2.3 GB on disk) and reused the existing T5 encoder. On the previous jazz-trio source, Base completed saxophone in 37.15 s and acoustic guitar in 21.64 s; peak Metal allocation 5.90 GB, process RSS 2.96 GB. Outputs are under `experiments/sam_audio/runs/base_jazz_trio/`. Against existing Small runs, Base acoustic-guitar target was nearly uncorrelated (r=0.030), so it is materially different; Base sax target correlation to Small sax target was 0.693. The tested Small guitar target was a flute-prompt output because no Small guitar run existed on this jazz source, so this is not a matched prompt comparison. Existing model target correlation with source and RMS are insufficient to quantify bleed or quality, and no direct listening assessment was performed. Result is inconclusive on this source; before freezing, use the controlled CC0 test where Small and Base can be compared on the same exact prompts and ground truth. No Demucs files or paid API calls were used.

## Milestone sequence

| Milestone | Depends on | Outcome | Workflow coverage |
| --- | --- | --- | --- |
| M0 — Plan and design agreement | Implementation authorization | Agreed scope, screen baseline, and validation targets | All |
| M1 — Technical feasibility | Experiment authorization; visual approval may follow | Verified provider/audio capabilities and operating envelope | W1, W4, W7, W8 |
| M2 — Foundation and persistence | M1 | Secure app shell, immutable media, jobs, project/lineage data | Cross-cutting |
| M3 — Vision and Discover | M2 | Real 5/10/20 generation with audition and annotation | W1–W2 |
| M4 — Central moodboard | M3 | Persistent collection and multi-selection | W3 |
| M5 — Combine and lineage | M4, M1 combination gate | Both combine modes, preview/save/reuse | W4–W5 |
| M6 — Music Layers | M5 | Synchronized controls and non-destructive versions | W6 |
| M7 — Add Instrument | M6, M1 instrument gate | Alternatives and independent matched layers | W7 |
| M8 — Voice & Melody | M6, M1 voice gates | Recording/upload and both adaptation directions | W8 |
| M9 — Project and export | M7, M8 | Portable references, sketches, stems, and creative brief | W9 |
| M10 — Release validation | M9 | Verified complete local product | W1–W9 |

M7 and M8 are independent after M6; this dependency statement does not authorize parallel agents. A feasibility blocker must be surfaced with evidence and an explicit scope/provider/design decision. Do not replace a blocked real capability with an unlabeled mock or mark its milestone complete.

## M0 — Agree the plan and visual baseline

- [ ] Review this proposal and confirm the local single-user delivery scope.
- [ ] Locate any existing finalised design assets; otherwise prepare screen compositions and tokens for approval without implementing the app.
- [ ] Confirm the exact screen baseline, responsive viewports, voice adaptation semantics, and adaptation-control explanation.
- [ ] Agree the representative hardware/browser/audio fixture set and live-provider test budget.

**Acceptance and tests:** map all nine workflows to screens/actions and milestones; review every state (empty, loading, partial failure, error, unavailable, simulated); confirm no DAW-style scope expansion. Record the approved visual reference and any approved deviations in PRODUCT_SPEC.md. A proposal or missing design asset is not evidence of design approval.

## M1 — Validate provider and audio feasibility

- [ ] Verify Stable Audio 3 access, authentication, request/result contract, limits, costs, and cancellation/idempotency behavior.
- [ ] Test text generation and any reference-conditioned operation the product needs. Verify that 20-item batches can be orchestrated within agreed limits.
- [x] Step 2B benchmarked pretrained six-source Demucs on the two Step 2A WAVs. All twelve stems passed full decode. Both unity-gain sums aligned at zero lag, with 22.56 and 23.45 dB reconstruction SNR. Four-thread M4 CPU inference took 5.91 and 5.93 s, with peak process RSS of 1.58 and 1.64 GiB. An independent local instrument classifier supported guitar, piano, percussion and synth identification. Solo/mute listening for bleed remains open. [Results, files and reproduction instructions](experiments/separation/README.md)
- [ ] Benchmark Librosa analysis and FFmpeg transformations/rendering against known fixtures.
- [ ] Prototype complete-sound mixing, annotated-element extraction/recreation, and instrument-only takes as bounded technical experiments after authorization.
- [ ] Evaluate Voice → Music and Music → Voice separately, including melody fidelity, alignment, and artifacts.
- [ ] Choose compatible dependency versions, canonical render format, hardware envelope, configurable upload/duration/layer limits, and conservative concurrency/spend limits.

**Acceptance and tests:** record actual output assets and listening notes for every experiment; supported/experimental/unavailable statuses must reflect evidence. Confirm real generation, bounded pitch/time processing, favourite-element reuse, independent instrument output, and both directional adaptation methods. Use unfamiliar instrument requests and low-confidence/noisy/atonal input as negative cases. Measure expected-resource behavior and capture failure recovery. If a required capability fails, document the gap and obtain an explicit revised approach; do not claim the named stack automatically solves it.

**Evidence:** dated provider contract references; dependency/model versions; representative hardware; timings/memory; sample IDs; cost; listening rubric and results. Do not store credentials or private media in the evidence directory.

## M2 — Establish app, data, and job foundations

- [ ] Scaffold the approved React/TypeScript/Vite/Tailwind client and FastAPI backend.
- [ ] Implement SQLite migrations, project records, immutable assets, annotations, operations, multi-parent lineage, and optimistic revisions.
- [ ] Implement safe ingest/media delivery, waveform derivation, durable worker queue, leases, idempotency, and recovery.
- [ ] Add server-only configuration, ignored local data, an explicit simulated adapter, capability reporting, and structured safe errors.
- [ ] Implement the approved navigation shell, project context, shared card controls, and basic accessibility.

**Acceptance and tests:** import a fixture and verify its checksum after processing; reject invalid media and traversal paths; enforce same-project references and reject lineage cycles/missing parents. Crash/restart at file publication and job checkpoints, including provider acceptance uncertainty, and demonstrate safe reconciliation without duplicate paid submission. Reload saved metadata with localStorage cleared. Test stale-tab revision conflicts, disk-full behavior, and secret redaction. Compare the shell to the approved design baseline.

## M3 — Build creative vision and Discover

- [ ] Implement prompt entry and exactly 5/10/20 result selection.
- [ ] Fan out durable per-item jobs with bounded concurrency and count-based progress.
- [ ] Display actual waveforms, audition controls, annotations, and save actions.
- [ ] Add more generations, safe failed-item retry, cancellation, and partial completion recovery.

**Acceptance and tests:** parameterize allowed batch counts and reject all others; every successful result has a distinct sound ID and retained prompt/provider metadata. A partially failing batch keeps its successes across reload and service restart; retries do not duplicate them. Additional generation appends. One audition plays at a time. Test no-credit/auth/moderation/rate-limit/timeout states. Separately demonstrate real generation with the approved provider test budget; mock-provider tests alone cannot close this milestone.

## M4 — Build the persistent central moodboard

- [ ] Persist add/remove/order and idempotent save-to-board behavior.
- [ ] Implement editable whole-sound/ranged annotations and explicit favourite-element selection.
- [ ] Implement multi-selection and project isolation, using the approved visual design.

**Acceptance and tests:** save several discoveries, edit notes, select multiple sounds, remove/re-add a sound, reload, and restart the backend. Verify membership/notes/identity persistence, valid annotation ranges, keyboard operation, and no cross-project selection. Removing a parent from the board must not remove its audio or descendants. Duplicate save actions create only one membership.

## M5 — Build Combine, preview, and reusable lineage

- [ ] Support complete sounds and selected favourite elements as distinct inputs.
- [ ] Expose reference/matching information, user overrides, method choice, and adjustable adaptation.
- [ ] Implement extraction/recreation labels and immutable intermediate derivatives.
- [ ] Implement preview/save/discard, all parent IDs, annotation snapshots, and recipe reuse.

**Acceptance and tests:** complete both combine modes with real outputs; verify zero adaptation preserves pitch/time and other settings record intended/applied changes. Test unsupported extraction, ambiguous analysis, and excessive transformations without silent substitution. Build A + B → C and C + D → E, remove A from the board, edit B's current annotation, and verify saved recipes and graph remain unchanged. Reuse C's recipe to produce another child. Fail an asset write/save transaction and confirm no visible broken child. Compare parent checksums before/after and record listening results for favourite-element retention and musical coherence.

## M6 — Build Music Layers and versions

- [ ] Implement a shared audio-clock transport with play/pause/seek/restart.
- [ ] Implement independent gain, mute, multi-solo, delete, undo, and reset semantics from PRODUCT_SPEC.md.
- [ ] Persist working edits/undo and immutable named versions with restoration to a working copy.
- [ ] Match offline rendering rules to live playback state.

**Acceptance and tests:** use eight aligned impulse/tone fixture layers for a proposed 60-second reference test. In offline rendered output, start/seek alignment must be within one sample; browser capture must show no more than 10 ms relative onset error or drift over the test window on the agreed reference device. Record real-time results separately from offline tests; adjust a target only with a documented review, never silently. Test pause/resume/repeated seeks, short-layer endings, gain ramps, and suspended contexts. Verify mute-over-solo behavior, multiple solos, undo of deletion/reset, reset to last saved/initial snapshot, and save/load across reload. Earlier version hashes and original checksums must remain unchanged.

## M7 — Build Add Instrument

- [ ] Accept free-text instrument, natural-language instructions, prominence, and alternative-take count.
- [ ] Use selected musical references and persist matching parameters.
- [ ] Audition alternatives and add a chosen take as a separate layer.

**Acceptance and tests:** exercise a familiar instrument and an unusual free-text request with multiple real takes. Verify instrument/reference text and parameters survive reload; chosen audio is an independent part with its own controls, and unchosen alternatives remain available. Muting the new part leaves the original unchanged. Reject or accurately disclose accompaniment leakage/unsupported isolation. Listening evidence must address instrument identity, reference compatibility, prominence, and artifacts; simulated or full-mix placeholders do not close the milestone.

## M8 — Build Voice & Melody

- [ ] Implement microphone capture and upload with source playback and content validation.
- [ ] Implement both directional adaptations using methods validated in M1.
- [ ] Implement optional engineering on derivatives with bypass and before/after audition.
- [ ] Disclose provider transfer for operations requiring uploaded audio.

**Acceptance and tests:** cover permission granted/denied, absent microphone, interrupted recording, invalid media, and upload limits. Perform Voice → Music and Music → Voice with distinct expected source/reference roles and retain both originals. Validate timing/pitch behavior against controlled monophonic fixtures and listen to realistic/noisy inputs. Verify every engineering step and bypass; saving creates a new child with complete settings. Do not describe coarse tempo/key adjustment as verified note-level melody matching.

## M9 — Build Project and export

- [ ] Assemble editable creative brief from vision, selected annotations, and settings.
- [ ] Select reference audio, sketch versions, and available stems/independent parts.
- [ ] Render and package ZIP output with immutable selection snapshot and manifest.

**Acceptance and tests:** export a project containing a two-generation lineage chain, extracted and recreated content, an added instrument, a voice derivative, and multiple layer versions. Verify archive paths, audio decoding, selected version/mute/solo/gain semantics, common stem duration/start, checksums, and all parent/ancestor metadata. Compare rendered audio to expected mix within the render pipeline's documented numeric tolerance. Missing ancestor audio must be explicitly marked omitted, never a dangling unexplained manifest link. Test failed/cancelled export and malicious filenames; existing project data must remain intact. Simulation labels survive export and descendant derivation.

## M10 — Validate the complete local release

- [ ] Run the complete W1–W9 journey on the agreed supported browsers and reference hardware.
- [ ] Verify final screens against the approved design and record visual review.
- [ ] Complete accessibility, memory/runtime profiling, job-recovery, backup/restore, and security checks.
- [ ] Write accurate setup, operation, troubleshooting, data storage, and test instructions for the implemented application.
- [ ] Record actual remaining limits and separate real, experimental, unavailable, and simulated behavior.

**Acceptance and tests:** automated domain/API/UI/end-to-end checks pass; listening acceptance for all required real audio features is recorded; reload/restart and backup/restore retain assets and lineage; provider outages and insufficient disk space do not corrupt work. Inspect built frontend, client traffic, logs, and exports for secrets. Test keyboard use, focus, reduced motion, contrast, and agreed responsive layouts. No required workflow is silently omitted, no simulated substitute is represented as real, and no unapproved design change remains. Public deployment is not part of this milestone.

## Evidence and completion policy

For every milestone, record in `docs/evidence/` once implementation begins:

1. Scope, date, revision, and applicable design approval reference.
2. Actual automated/manual checks and commands, with pass/fail outcomes.
3. Synthetic/licensed fixture IDs, expected properties, and original checksums.
4. Real-provider tests, cost, model/tool versions, and qualitative listening notes separately from mocked tests.
5. Screenshots where visual acceptance matters; memory/timing measurements where relevant.
6. Remaining defects, limits, and explicit decisions before marking complete.

No application tests or live generation success are claimed. Offline experiment checks are recorded separately above. Do not check off implementation work merely because its plan exists.

## Add Instrument exact-source conditioning — 2026-12-06

- [x] Wire the normal Add Instrument action to audio-to-audio with the exact original WAV/MP3 and source-derived guidance; retain request receipt and original/playback hashes.
- [x] Keep transformed mixes comparison-only; evaluate extracted candidates using existing separation tools without changing SAM or its gates.
- [x] Verify backend, voice/audio and browser regressions using local fixtures and mocked provider submission. See `docs/evidence/add-instrument-conditioned.md`.
- [x] Run the single approved 8-credit call through the normal Add Instrument button using the exact original voice MP3. Provider succeeded with an 11-second transformed mix; piano isolation was negligible. No publication or retry.
- [ ] Complete human listening; comparison files are in `data/add-instrument-conditioned-review/listen.html`.
- [ ] Obtain a usable separate matched instrument before marking Add Instrument complete. Both cached real transformed mixes failed acceptance; neither was published.
