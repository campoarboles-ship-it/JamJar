# Milestone 8 — layer preparation, audition and duration

JamJar uses one layer catalog in Music Layers and Combine. Meaningful layers appear by default. Show all reveals quiet, rejected and unavailable records with their status. Whole-mix extraction auditions are playable but cannot be selected as combination ingredients. Residuals are labelled and retain the existing signal-quality evidence. An estimated stem's loudness cannot establish its purity. No separation model was rerun to make these comparisons.

Saving to Moodboard requests local preparation after updating the board. A single worker handles the Demucs first pass, with up to 20 active or pending jobs and duplicate suppression by source path and checksum. Cached layers bypass the worker. Moodboard, Combine and Music Layers expose queued, running, ready and failed states. Retry is explicit. The queue is process-local and a backend restart can interrupt it. The existing bounded SAM workflow remains available through Music Layers. The save-time worker never submits generation or SAM requests. Tests simulate an in-flight worker and failure rather than running Demucs.

Cached rock requests took about 14 ms to acknowledge preparation and 12 ms to return Combine ingredients in the local test client. Historical uncached M4.1 first-layer availability was 8.42 s. This milestone moves that wait off the save action, without a new end-to-end measurement of uncached Demucs runtime. Combine requests musical estimates separately from the first catalog response.

## Audition and duration

- Play starts the shared Web Audio clock from zero with the clicked layer audible. Unmask changes gain on the already scheduled clock. Mute, solo, volume, restart and scrub are available. Original and preview playback pause the audition.
- Desync keeps an independent offset for an ingredient on that clock. Changing it replaces only that ingredient's source node. The render applies the recorded delay after selecting the region, with a short fade into or out of silence. Audition hears original stems with those offsets. The rendered preview also applies the chosen alignment and region.
- New drafts target 15 seconds. For a longer, unverified phrase, JamJar keeps the available common region instead of assuming a four-beat boundary. A user can explicitly choose a shorter region and repeat it to 15 seconds. A 25 ms overlap applies equally to the selected stems, preserving same-source timing unless a layer is detached. If the chosen region does not fit every layer, JamJar reports why it did not repeat. Repeated attacks and phrase discontinuity can still be audible. Existing drafts retain their chosen duration.
- Recipe version 5 records delays, desync, target and actual duration, repetition count per component, loop start/length, crossfade, crop, gain, and warnings. Loop/offset edits invalidate the prior preview. Existing compatibility review, tempo/key correction, adaptation limits, and reusable saved ingredients continue.

## Cached audio evaluation

[A/B listening page](../../data/milestone8/listen.html) and [full recipes and metrics](../../data/milestone8/report.json). The test script verifies the input hashes. The jazz piano/bass baseline was rendered with the frozen M6 runner. Other baselines reuse the M7 renders.

| Pair | Previous → current duration | Result |
| --- | --- | --- |
| Rock guitar + drums | 13.00 → 14.47 s | Same beat crops and alignment. Same-BPM sources retain unverified phrase placement. |
| Rock guitar + bass | 13.00 → 14.47 s | Uncertain harmony, pitch preserved. |
| Rock guitar + guitar | 13.00 → 14.47 s | Key estimates still cannot settle melodic compatibility. |
| Multiple rock instruments | 13.00 → 14.47 s | Same-source timing and levels retained. |
| Rock bass + guitar, uncertain key | 13.00 → 14.47 s | Uncertainty still limits automatic pitch changes. |
| Jazz piano + bass | 13.65 → 14.25 s | Same-genre pairing with unresolved harmony/phrase compatibility. |
| Jazz guitar + mixed residual | 14.30 → 14.54 s | Residual remains mixed. No improvement to bleed is claimed. |
| Cross-genre rock guitar + jazz drums | 14.30 → 14.91 s | Existing stretch retained. Groove and attack quality require listening. |
| Rock guitar + drums, explicit repeat | 13.00 → 15.00 s | Four-second region, three joins on each stem, 25 ms crossfade, 0.35 s delay on one stem. |

Peak values were at or below roughly 0.95 full scale across the nine outputs. Warm renders took 0.040–0.105 s versus 0.034–0.088 s for the comparable cached M7 pairs. The first M8 render took about 1.98 s including cold analysis overhead. These timings exclude queue wait, HTTP and browser decode. The signal metrics do not establish beat accuracy, harmonic compatibility, transients, or whether instruments remain perceptually distinct. The shorter baseline and extended output also cover different excerpts. Listening verdicts on audible bleed, repeated attacks and musical fit remain open. No automatic beat, downbeat, phrase or chord matching improvement was established.

## Tempo-aware generation feasibility

The [text-to-audio contract](https://docs.stability.ai/api-reference/stable-audio/text-to-audio) accepts a prompt, duration, seed and generation settings. It has no BPM, meter, key, phrase or beat-exact loop parameter. Each submission yields one generation ID. JamJar's current 2/5/10 choices would use separate submissions, priced at 16/40/80 credits (US$0.16/$0.40/$0.80) at the [listed rate](https://docs.stability.ai/pricing). Seeds control variation, so holding or varying seeds should be tested separately from musical constraints. A 15-second file duration does not establish a musical loop. No quota was measured. The existing adapter handles explicitly rejected rate-limit responses separately from ambiguous submission errors and never blindly resubmits the latter.

Two archived prompts specified approximately 90 BPM and A minor. Local analysis estimated 92.29 BPM and A major with weak profile correlation (0.30) for acoustic, and 117.45 BPM and E minor (0.80 profile correlation) for electronic. First beat estimates were 0.070 and 0.209 s. Their archived generation times were 13.51 and 12.89 s. Style differed, meter/phrase agreement was unverified, and the uncontrolled historical seeds cannot answer whether systematic seeds improve compatibility.

A future controlled experiment would compare two baseline outputs against two outputs with a shared explicit BPM, 4/4, a fixed key, and an eight-bar no-intro arrangement. For example, eight bars at 128 BPM occupy 15 seconds. Keep instrumentation and generation settings constant and use the same two nonzero seeds across conditions. Measure beat intervals, downbeat uncertainty, harmonic/chroma agreement, loop seam and blind listening. Four calls would cap the test at 32 credits (US$0.32) and an estimated 30–60 seconds under normal service based on prior runs. Latency and failures can exceed that estimate. A live test would need explicit approval. Record each accepted ID and partial output, poll accepted IDs rather than submitting again, and stop on ambiguous submission. This milestone made zero provider calls and spent zero credits.

## Checks

Backend tests cover catalog equivalence, silent filtering, suggestions, queued-job deduplication, failure and retry, rendering/cache and existing recipe behavior. A controlled audio test verifies the crossfade, exact 15 seconds, the initial 350 ms silence of a detached part, bounded peak and source immutability. Browser tests exercise existing journeys plus one shared start, Unmask without another start, a single node rescheduled on delay correction, stale-save prevention, and reopening the saved combination. The local listening set is evidence for human review. Speculative automatic phrase selection was deferred because detection and better-sounding joins need listening evidence. Astra xhigh could help evaluate competing detectors, but the current deterministic rendering and workflow did not need it.
