# JamJar repair evidence

December 6, 2026. The clean application checkpoint `7198a0908cf4e33f7e2a73e40f85ea196158b8e2` matched GitHub's `codex/milestone-10-instrument-discovery` before work began. The accepted GitHub `main` was `9e6f066531f7a033e3fbbdeb99ccdbf31e28ab41`. The repair uses `codex/jamjar-repair`. This checkpoint preserves the actual previous branch. Existing sources, models, local catalog, and browser annotations were left in place. Integration tests used copied local indexes and cached stems in ignored `data/repair-check.*` directories.

## Acceptance checklist

| Brief section | Status | Evidence |
| --- | --- | --- |
| 1. Checkpoint and isolation | Verified | Uploaded checkpoint matched before branching. Tested with copied stores and fresh Chrome contexts. |
| 2. Saxophone rejection | Measured, listening pending | Five archived rejected cases, exact model inputs and signal gates documented below. Artifacts are available for A/B. |
| 3. Demucs and SAM | Implemented and tested | One shared catalog, annotation before prompt, bounded automatic residual searches, source hash guards, atomic publication and queued cancellation. Explicit separate auditions of the original or a usable Demucs layer. |
| 4. SAM latency | Benchmarked, warm worker deferred | One cold and one warm request in the prototype plus a disposable baseline. Warm inference changed the result and stays outside the app. Idle eviction measured and crash recovery tested with simulated process loss. |
| 5. Outcomes and retry | Implemented and tested | Concise outcome, expandable input/target/remainder, cache disclosure, queued cancellation and alternate input. Reopening a valid cached result spends no inference. |
| 6. Add Instrument | Partial | New, real audio-conditioned provider integration with consent, persisted request state, compare/discard, and explicit separate mix save. Mocked application journey verified. Independently playable accompaniment and synchronized overlay are pending musical validation. |
| 7. Palette and first paint | Implemented and tested in Chrome | Pale pink, aubergine and terracotta across five workflow views and Add Instrument. Render-blocking styles, explicit colour schemes, high-contrast status panels and styled native selects. The intermittent first-paint defect could not be reproduced on the checked-in baseline. |
| 8. Generation and Combine | Regression verified, musical listening pending | Batch history, prepared layers, synchronized playback, manual overrides, saved recipes and target duration checks pass. Close-tempo clash advice uses the existing first tracked beat estimates. Musical and coordinated-batch quality remain open. |
| 9. Verification | Automated tests passed, listening pending | Chrome, API and synthetic audio tests described below. Hearing and labelling the instrument in a real track still requires listening. |
| 10. GitHub | Review branch | Review the staged commits on `codex/jamjar-repair`. Restore code via a separate checkout or `git show` without moving the live library. |
| 11. Model and provider budget | Verified | One approved Stable Audio request, three offline SAM Base runs, zero Demucs runs for the benchmark, no new checkpoints. No automatic provider resubmission. |

## Why the saxophone was rejected

These records are all completed Base FP16 MLX inference runs, marked fresh in their archived analyses. Each searched the original Demucs `other.wav` for that recording. The archived runner configuration was seed 42, midpoint solver, step 1/16, decode chunk 50. A replay of a valid cache entry now reports that explicitly. Source IDs below can be looked up in the local catalog. The [comparison page](../../data/repair-evidence/listen.html) includes each original, exact input, rejected target and returned residual.

| Source | Normalized prompt | Target vs input | Recorded gate | Runtime |
| --- | --- | ---: | --- | ---: |
| Jazz fixture | tenor saxophone | −4.86 dB | Remainder RMS 0.0272% of input, below 4% | 26.09 s |
| `generated_1fc44ac2bf82` | saxophone | −5.62 dB | Reconstruction error 0.678, above 0.50 | 26.03 s |
| `generated_2e63877f7592` | saxophone | −107.52 dB | Target RMS 0.000000525, below 0.001 | 25.49 s |
| `generated_3c72db6a5e55` | saxophone | −7.71 dB | Reconstruction error 0.587, above 0.50 | 24.07 s |
| `generated_4abaaa565af1` | saxophone | −13.85 dB | Reconstruction error 0.577, above 0.50 | 25.21 s |

The jazz search used `c80c30c69cd7a07b1574_38e5bcd3/other.wav` and returned run `81d98cab3b39824b7014_1856596e`. The 15 s target had RMS 0.06191, 0.985 correlation with the input, reconstruction error 0.448, and zero clipped fraction. Jazz was previously described as saxophone and guitar led. On these archived files the earlier original-mix SAM saxophone estimate correlates 0.713 with Demucs Other and 0.465 with Demucs Guitar. This supports auditioning both, with stronger evidence for Other. It does not prove either instrument identity or how much bleed is audible. Guitar RMS was 0.1665. The other four standard categories all measured below RMS 0.00018. The original-mix target and remainder both contain substantial signal, unlike the residual-only result. No new human listening judgment is claimed.

A nearly dominant target could be useful as an audition even if its remainder is quiet. Signal checks alone cannot validate whether it is the requested instrument. A synthetic swap of two true components still passes additivity checks, while a duplicated input and a silent target fail. No gating thresholds changed. Rejected outputs remain available separately for review and cannot become Combine ingredients.

## Local latency and reproducibility

All three runs used the same 15-second jazz Other asset and Base settings. Reproduce only when the local MLX checkpoint is available and a three-run benchmark is wanted:

```sh
backend/.venv/bin/python experiments/sam_audio/benchmark_worker.py \
  data/separated/jazz/c80c30c69cd7a07b1574_38e5bcd3/other.wav \
  data/repair-evidence/sam-repeat
```

| Seconds unless noted | Disposable | Worker cold | Worker warm |
| --- | ---: | ---: | ---: |
| Wall | 26.319 | 25.807 | 23.032 |
| Startup and teardown overhead | 0.199 | 0.076 startup | 0 |
| MLX imports | 0.846 | 0.786 | <0.001 |
| Model loading | 1.093 | 0.847 | <0.001 |
| Audio preparation | 0.079 | 0.066 | 0.064 |
| Inference | 23.779 | 23.730 | 22.695 |
| WAV writing | 0.005 | 0.005 | 0.004 |
| Quality and metadata | 0.315 | 0.293 | 0.265 |
| Peak RSS, decimal GB | 2.11 | 3.07 | 3.12 |
| Peak Metal allocation, decimal GB | 5.89 | 5.89 | 5.89 |

The worker requests were uncontended and their measured worker-lock wait was below 1 ms. The app now records its layer-preparation queue wait separately. Metal and RSS are independent readings and should not be added to estimate unified memory. Eight-second idle eviction succeeded. The cold worker and disposable outputs had matching SHA-256s. The equally seeded warm run returned a nearly silent target (−97.53 dB) and different hashes. Keep disposable inference, which reproduced the archived rejection. No solver change was tested. [Local benchmark JSON](../../data/repair-evidence/sam-8074fc/benchmark.json)

## Add Instrument

The visual picker sends multiple chosen names and an optional role in one audio-to-audio job. A real job requires the user's explicit upload and credit consent. The UUID fences duplicate submissions. Server interruption leaves the request and any provider ID on disk. No automatic POST retry occurs. The preview plays separately from the original. Save adds a separate Moodboard sound with parent ID, original and output checksums, prompt, strength, target duration and request ID. Discard removes it from the active preview while retaining the local job record.

The [official endpoint](https://docs.stability.ai/api-reference/stable-audio/audio-to-audio) describes transformation and asynchronous retrieval. The archived conditioned piano run uploaded the jazz reference at strength 0.35 and returned a full mix in 14.675 s. Its source-to-output waveform and onset correlations were 0.838 and 0.878. The one approved repair request was a **text-only** soft felt piano candidate, guided by the cached jazz estimates. It uploaded no audio, used one successful generation at the published maximum of eight credits (US$0.08), and produced a playable 15.000 s WAV in 13.328 s. [Published provider pricing](https://docs.stability.ai/pricing)

The text-guided result measured about 129.2 BPM against 152.0 BPM for the source. Both estimated E major with uncalibrated confidence of 0.478 (candidate) and 0.606 (source). Meter and downbeats remain unverified. The new WAV is separate, but these results do not establish a piano-only performance that fits the source's timing or voicing. No automatic accompaniment overlay or independent-layer save is enabled. This milestone used the archived conditioned response for real audio comparison and mocked the new in-app conditioned submission, including the failure and duplicate cases. [Play both outputs](../../data/repair-evidence/listen.html)

## Screenshots and regression

At 1440 px and 390 px, Chrome captured the Creative Brief on mount, after settling, on Discovery, and after reload. It sampled the first mounted form and later frames in light and dark system modes. After repair the palette was identical across samples even with a 300 ms stylesheet delay. The root uses the pale-pink light scheme, the prompt is explicitly aubergine, and the supplied transparent logo is preserved. The screenshot set also includes Moodboard, Music Layers, Combine and Add Instrument with an instrument selected. Those views fit both viewport widths without horizontal overflow. [Local visual evidence](../../data/repair-evidence)

The frontend build and seven Chrome journeys passed. The backend milestone suite passed 16 checks and skipped one NumPy-dependent check that passed with the audio suite. The repair suite passed six checks. Five audio-environment checks passed, including synthetic wrong-target and duplicate behaviour, playback offsets, repeat boundaries and saved duration. The cached acoustic/electronic mix example remained playable and preserved ancestry. The prior [rock and jazz comparison set](../../data/milestone9/listen.html) remains useful for reviewing joins and timing. No new automatic downbeat, looping, or harmonic matching algorithm was added. No additional tracks were generated to investigate coordinated batches.

To recover code without touching project media or browser preferences, inspect the previous checkpoint with `git show 7198a09:backend/layers.py`, or start that revision from a separate checkout and its own `JAMJAR_DATA_DIR`. Keep the local `data/`, model directories, `.env`, experiments and browser profile in place.
