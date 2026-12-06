# Milestone 10 · Instrument discovery and Add Instrument pilot

## Baseline

The checkout was `/Users/santiagocampo/Documents/ChatGPT/Music Tech Hackathon`. Local `main` and GitHub `main` matched at `9e6f066531f7a033e3fbbdeb99ccdbf31e28ab41`. The baseline contained both the frontend and backend and had no local edits. The app sidebar used a Milestone 8 label even though the checked-in renderer, recipes, logo and evidence included Milestone 9. Four baseline browser journeys passed and the branding test failed on the old label. Implementation proceeded on `codex/milestone-10-instrument-discovery`.

The baseline tracked earlier SAM result WAVs. The branch untracks derived target, residual and assembled test mix WAVs while preserving the local copies. The Jazz trio demonstration source and licensed source samples are intentional fixtures. API keys, model weights, virtual environments, caches, generated library audio, and the new pilot output are ignored. No provider response report containing request identifiers was staged.

To inspect the accepted baseline without moving the active branch or touching audio, use `git show 9e6f066:backend/layers.py` or make a separate checkout of that commit. Existing local audio, model caches and the browser workspace are separate from the source branch. The browser regression run and backend integration tests used a separate ignored `JAMJAR_DATA_DIR` with copies of the cached stem directories and library index.

## Shared instrument discovery

Save-time preparation formerly stopped after Demucs. Only Music Layers requested incremental SAM. The source and models were present, and archived jazz searches had also been rejected by the signal gate. Now one local background job owns the Demucs first pass and up to two candidate searches. It publishes Demucs as soon as available and updates the same versioned catalog in both views. Polling reports queued, basic-separation, candidate-search, completed or failed states. Preparation is deduplicated by source identity and checksum. The existing model lock serializes background and manual changes. Accepted target and replacement residual are committed together. Previous assets remain on disk for saved recipes. Legacy interrupted attempts can be resumed from the last published layers.

Candidate order is annotation, then original prompt. Instrument names are search hints. Archived jazz residual trials rejected saxophone and flute, and that rejection remains available to inspect. The controlled test proves the second search used the first accepted search's new residual. This checks orchestration, not real isolation. The existing signal gate covers negligible energy, redundancy, clipping and mismatch in duration/reconstruction. It cannot identify an instrument or establish perceptual leakage. An optional audio classifier was deferred. The existing AudioSep evaluation showed crosstalk and a new classifier would require validation and licensing review.

Manual Find another instrument defaults to Background / Other. The original-mix option is explicit and yields a separate audition that cannot be selected as an independent ingredient. Failed or rejected attempts keep accepted layers. Combine preserves manually edited choices while new catalog revisions arrive.

## Generation batches and appearance

Each batch records its submitted prompt, requested count, duration, result IDs and errors. Results become visible as they are indexed, with their own batch association. Interrupted batches can show already indexed results. A duplicate batch ID cannot submit paid requests again. Older audio remains in Existing library. A failed batch stays empty. The retired localStorage migration had compared result count to the editable next-request count. The new batch record owns both original request settings and returned references.

The Creative Brief contained conflicting light and aubergine declarations for the same panel and textarea in a stylesheet injected through the JavaScript entry. The conflicting light rules were removed and the stylesheet links now load from the HTML head. The first mounted frame, focus and subsequent recorded styles in Chrome use the same aubergine panel and dark input. The heading accent uses terracotta and the background remains pale pink.

## Approved paid feasibility

One Stable Audio 3.0 [audio-to-audio](https://docs.stability.ai/api-reference/stable-audio/audio-to-audio) submission uploaded the 15-second cached Jazz trio source after approval. It requested brief soft felt-piano chords, keeping the saxophone and fingerpicked guitar, at conditioning strength 0.35. Maximum one submission. Actual cost was eight credits (US$0.08) at the [published price](https://docs.stability.ai/pricing). No retries or other paid submissions occurred. The local report records the generation ID and checksum. No keys are included in the report or the browser.

The 15.000-second returned WAV decoded successfully. Submit took 2.83 s, the first result check returned pending in 0.44 s, and final retrieval took 1.22 s including the result response. End to end was 14.675 s including result polling and local validation. Provider compute and download transfer cannot be separately inferred from these wall-time measurements.

Mono waveform correlation with the original was 0.838 at zero lag and onset-envelope correlation was 0.878. The measured downsampled peak was 0.817 full scale. Those measurements and the request to retain the source performance are evidence of a transformed mix. They don't prove a clean piano or even that a piano is clearly audible. Add Instrument lets the user compare the original to this one result, with mute, gain and discard. There is no layer acceptance or automatic overlay. Other descriptions and references show the pilot limitation. The raw result and report live in ignored local storage.

[Original pilot source](../../experiments/open_vocab/input/generated_jazz_trio.wav) · [Transformed preview](../../data/add_instrument_pilot/jazz-soft-piano/transformed-preview.wav) · [Local request and result record](../../data/add_instrument_pilot/jazz-soft-piano/report.json)

## Combine and verification

Current playback, Unmask, Desync and looping continue through the same render path. A shorter one-pass preview now describes the actual common duration. Repeat previews keep their recorded target and crossfade period. The [Milestone 9 listening set](../../data/milestone9/listen.html) remains the representative before/after reference for the rock mismatch and loop seams. The cached rock pair shares an estimated tempo, but its first tracked beats differ by about one beat. Phrase and melodic compatibility remain unverified. This milestone adds no new automatic alignment rule.

Backend integration covers batch isolation, partial failures, replay prevention, published catalog parity, annotation priority, interruption, atomic residual sequencing, cached reuse, original hashes and saved recipe lineage. The API suite passed 16 checks with the NumPy quality check deferred to the five passing audio-environment checks. All seven Chrome journeys and the frontend build passed. A cached two-layer alignment/render took 0.077 s inside the renderer, excluding subprocess startup, API handling and decode. No new local separation latency was measured. Cached routine validation made zero Demucs or SAM runs. The one paid result has not received human listening acceptance.
