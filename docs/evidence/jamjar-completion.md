# JamJar completion milestone

December 6, 2026. Work began on the clean, pushed checkpoint `c9f5ef859c809d7f146ac928d385efaf72a782a3`, verified on GitHub as `codex/jamjar-repair`. The accepted main SHA was `9e6f066531f7a033e3fbbdeb99ccdbf31e28ab41`. Changes are on `codex/jamjar-completion`. Browser and backend tests used separate ignored clones of the local catalog. Live paid tests used the two approved fixture WAVs and saved/discarded their outputs within the browser test catalog.

## Acceptance checklist

| Brief section | Status | Evidence |
| --- | --- | --- |
| 1 · Protect baseline | Passed | Verified GitHub checkpoint before branching. Tests used cloned catalog directories. |
| 2 · First paint | Partial | Corrected measured low contrast and stabilized initial draft rendering. The reported intermittent colour flash did not reproduce in the tested Chrome conditions. |
| 3 · Full palette | Passed in tested views | Dark aubergine prompt and status panels, pale surfaces, terracotta accent and original transparent artwork. Wide/mobile screenshots and native control contrast checks. |
| 4 · SAM extraction | Passed on controlled fixture | Fresh resident SAM produced a playable saxophone target and replacement residual through the actual app. Archived jazz rejection reproduced in the app with comparison files and an alternative input. |
| 5 · SAM latency | Passed on tested cases | Explicit per-request noise produced identical cold and warm WAVs for the controlled input. Warm runtime improved by 2.71 seconds. Production uses the serialized resident process with timed eviction. |
| 6 · Repeatable Add Instrument | Passed for transformed mixes. Independent accompaniment remains partial. | Two approved live browser requests, one saved and one discarded. Mocked failure and distinct follow-up pass. Full mix disclosure appears before upload consent. |
| 7 · Generation, Layers and Combine | Automated checks passed. Musical listening pending. | Batch isolation, shared catalog, audition, recipe lineage, duration and repeat checks. Approximate whole-beat advice uses the existing timing estimate. |
| 8 · Generation responsiveness | Passed for app polling and measurement | Polling transfers the active batch’s references instead of the whole library. Response timings separate provider wait, download, validation and renderer time. Fresh text-to-audio wait was not benchmarked. |
| 9 · Validation | Automated and measured checks passed. Human listening pending. | End-to-end browser paths, known labelled input, live preview/save/discard, archived failures, worker timings, audio and screenshots. |
| 10 · GitHub delivery | Dedicated review branch | Compare this branch to the verified baseline. Working assets, API credentials and generated WAVs stay outside Git. |
| 11 · Model and credits | Passed | Two approved successful provider calls, five local SAM passes, one successful Demucs pass and two Demucs format failures before inference. No model downloads or extra agents. |

## Saxophone separation and rejection

The [CC0 controlled fixture](../../experiments/sam_audio/runs/controlled_cc0/README.md) has independently labelled tenor saxophone, flute and acoustic guitar source stems. Fresh Demucs initially refused the native 48 kHz mono fixture before inference. The adapter now supplies a temporary 44.1 kHz stereo copy when needed. Demucs first published usable layers in 9.35 seconds on the next run. The fixture copy retained its source hash `6e0364b8ea755be721204891e2fca2427631ba944fcb2fc05d531c6a2b9cf55f`. The previous Demucs cache was subsequently reused.

The real app later queued the same fixture from Moodboard with the annotation “Keep the warm tenor saxophone.” Its new SAM Base FP16 extraction searched Demucs `698df02d40967bcebc4d_25132a2b/other.wav` using the normalized prompt `tenor saxophone`. The signal gate accepted both WAVs and atomically replaced the background with the remaining audio. The valid run is `2dbcd2d2df3075272411_a0c3df02`. The browser started playback of the target and verified identical catalog revisions and suggested assets in Music Layers and Combine. A negative test simulates a completed runner and passing metadata with no WAV pair. The attempt fails and the background is retained.

| Signal compared with original isolated CC0 tracks | Saxophone projection | Flute projection | Guitar projection |
| --- | ---: | ---: | ---: |
| Demucs Other sent to SAM | 0.740 | 0.960 | 0.0019 |
| Earlier disposable SAM target | 0.418 | 0.00005 | 0.00059 |
| Explicit-noise resident SAM target | 0.427 | 0.00057 | 0.00035 |
| Explicit-noise replacement residual | 0.0068 | 0.536 | 0.00050 |
| Demucs Vocals | 0.203 | 0.017 | −0.0034 |
| Demucs Bass | 0.032 | 0.0019 | 0.991 |

The linear coefficients come from simultaneous waveform projection onto the known stems. They describe measured content and level, not perceived clarity. Saxophone SI-SDR was −2.60 dB in the Demucs input, 8.29 dB in the disposable target and 8.19 dB in the explicit-noise target. Gain and other artifacts remain visible in the reconstruction error of 0.434. The target is a real component, and some saxophone remains in the separate Demucs Vocals layer. An explicit alternate-input search of a dedicated stem is an audition with that stem as provenance. It cannot enter Combine as an additive ingredient.

For the earlier generated jazz rejection, the exact input was `data/separated/jazz/c80c30c69cd7a07b1574_38e5bcd3/other.wav`, with prompt `tenor saxophone` and fresh SAM Base FP16 MLX inference using seed 42, midpoint 1/16 and decode chunk 50. The target from `81d98cab3b39824b7014_1856596e` was −4.86 dB relative to the input, correlated at 0.985 and left just 0.0272% relative RMS in its residual. The 4% minimum remainder gate rejected it. With explicit noise the benchmark repeated this negative example and produced a negligible target. Digging into the generated jazz case cannot establish exact instrument identity without isolated ground truth. The prior evidence suggested that Demucs Other carried more sax-related signal than Guitar. Both can be auditioned without publishing a layer. [Originals, actual inputs, targets and residuals](../../data/completion-evidence/listen.html)

## Resident SAM timing

The previous prototype returned different audio for a seeded warm repeat. Explicit noise uses an MLX key per request and retains midpoint, 16 steps and the decode chunk size. Both repeated controlled target and residual SHA-256s matched. The app also generated the valid WAV pair through the normal queue. The existing gate kept both archival and new jazz trials out of the catalog.

| Seconds unless noted | Disposable, previous method | Explicit worker cold | Explicit worker warm | App cold |
| --- | ---: | ---: | ---: | ---: |
| Total request | 26.695 | 24.008 | 21.300 | 25.251 |
| Startup and teardown overhead, or worker handshake | 0.234 | 0.062 | 0 | 0.104 |
| MLX imports | 0.858 | 0.758 | <0.001 | 0.962 |
| Model loading | 1.060 | 0.916 | <0.001 | 1.087 |
| Audio preparation | 0.095 | 0.074 | 0.059 | 0.083 |
| Inference | 24.137 | 21.896 | 20.932 | 22.700 |
| WAV writing | 0.005 | 0.004 | 0.004 | 0.008 |
| Signal checks and audio metadata | 0.295 | 0.293 | 0.301 | 0.294 |

Worker lock wait was below 1 ms in the measured runs. The app records its preparation queue and model lock waits separately. The explicit benchmark reached 2.53 GB peak RSS and 5.89 GB peak Metal allocation. These are distinct measurements. The idle eviction probe succeeded at eight seconds. Production waits 90 seconds, serializes requests, and starts a replacement process on the next job if a worker fails. A mocked crash verifies that the failed job is not blindly retried. Use `JAMJAR_SAM_PERSIST=0` to run the same explicit-key method in a disposable process. Cache identity includes the audio hash, prompt, model, method and signal-gate version. Archived outputs remain inspectable. [Benchmark measurements](../../data/completion-evidence/explicit-noise/summary.json)

## Two live Add Instrument requests

The [official operation](https://docs.stability.ai/api-reference/stable-audio/audio-to-audio) accepts the selected audio and instructions and returns an asynchronous request ID. JamJar identifies it as a transformed full mix before asking for approval. Requests have independent IDs, one provider POST, original hashes, settings, status and replay protections. The form can open old previews from request history or start another request while preserving an unsaved preview. A loved instrument can be suggested from a usable shared layer. Manual choices are retained.

| Approved upload | Browser outcome | Submit | Observed provider wait | Download | WAV validation | End to end |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 15 s jazz fixture, muted trumpet | Preview played and saved as a separate reference | 3.129 s | 11.039 s | 1.150 s | 0.113 s | 15.433 s |
| 15 s electronic fixture, soft felt piano | Preview played and discarded in the isolated app | 3.035 s | 11.393 s | 0.646 s | 0.091 s | 15.173 s |

The first test harness lost its polling URL after submission. The stored request was reopened, played and saved before the second request. No extra provider submission was made. The wait includes polling cadence and network time to response headers. Neither column claims internal provider compute time. Total two successful generations, 16 credits or US$0.16 at the published price. [Stability AI pricing](https://docs.stability.ai/pricing)

Both outputs were 15.000 seconds. Zero-lag waveform correlations with the originals were 0.849 for jazz and 0.839 for electronic. Estimated tempo changed from 152.0 to 99.4 BPM for the jazz pair and 117.5 to 89.1 BPM for the electronic pair. Estimates can pick different pulses. None of these measurements establishes isolated trumpet or piano, synchronization, or musical fit. Independent accompaniment remains unavailable. No new human listening verdict is claimed. [Compare the live outputs](../../data/completion-evidence/listen.html)

## Visual and regression checks

Chrome fresh contexts tested 1,440 px/light mode and 390 px/dark mode, first mount, settled frames, navigation and reload, with a simulated 300 ms stylesheet delay. The checked-in baseline reproduced the weak disabled-control and secondary text styling. Its first mounted and settled colours matched in the sampled conditions, so the intermittent transition's original cause remains unverified. A single stylesheet loaded in the document head now supplies the palette and component styles. Draft controls are initialized before the first render. The browser test checks the saved reference count and at least 4.5:1 contrast on the sampled labels, helper text and disabled action. Native selects retain their keyboard behaviour. Screenshots cover the six main views, cold/settled/reload/navigated states, and a real archived batch. [Desktop first paint](../../data/completion-evidence/completion-1440-initial.png) · [Narrow reload](../../data/completion-evidence/completion-390-reload.png) · [Screenshot directory](../../data/completion-evidence)

The frontend build, ten Chrome journeys, 24 backend checks and five audio-environment checks passed. The NumPy check skipped in the small API environment passed in the audio environment. Tests cover failed batch isolation, history on reload, scoped progressive results, cancellation and stale input, missing SAM outputs, shared catalog, provider failure and retry, saved and discarded previews, synchronized transport, offsets and repeat/recipe duration. Browser verification opened and started all 15 WAVs in the listening page. The repeat renderer is unchanged. The cached rock and jazz [comparison set](../../data/milestone9/listen.html) remains available. Whole-beat suggestions are based on BPM and leave beat, downbeat, phrase and harmony decisions to audition. Cached acoustic/electronic rendering measured roughly 0.082 s inside the renderer, exclusive of analysis and subprocess startup.

For recovery, inspect the prior version with `git show c9f5ef8:backend/layers.py`, or check out `c9f5ef8` separately. Keep the live workspace data, original WAVs, experiment assets, model directories, credentials and browser profile in place.
