# JamJar layer workflow milestone

December 6, 2026. The clean local checkout and the GitHub head of draft PR #3 matched `2d2514fd4dc43af869717e4c14a41cafba2ef0ee` before work began. GitHub main was `9e6f066531f7a033e3fbbdeb99ccdbf31e28ab41`. Implementation and evidence are on `codex/jamjar-layer-workflow`. Playback and writing tests used separate ignored local catalogs and the saved live library was left in place.

| Requirement | Result |
| --- | --- |
| SAM review and manual promotion | Passed on two cached jazz cases, with actual playback, atomic replacement, availability in both layer views and undo. Also tested a cached flute review. |
| Add Instrument | Passed text-only candidate playback, synchronized A/B, Unmask and offset. A synthetic candidate passed explicit acceptance and undo. Real piano awaits human review of instrument identity and musical fit. |
| Exact generation request | Passed typed count, fractional seconds, validation, partial batch isolation, reload and a 4.125 s saved mix using a mocked provider. Fractional live provider behaviour remains unverified. |
| Voice | Passed fake-microphone capture and local audition in Combine. Upload preserved exact source bytes. A human voice-to-accompaniment listening trial remains open. |
| Existing Combine and visual behaviour | Passed the existing Combine checks and new layout captures. The intermittent first-load flash did not reproduce in the tested Chrome conditions. |
| Provider budget and model runs | One explicitly approved text-only Stability Audio call. No new SAM or Demucs inference, and no model downloads. |

## Review as layer

User listening identified potentially useful saxophone somewhere in the diagnostic files. The synchronized review exposes the original, search input, estimated target, returned residual and other available stems. Switching preserves the shared playhead. The search input and residual can contain a mixture, and signal checks cannot identify instruments by ear.

| Recording | Candidate and result | Measured evidence |
| --- | --- | --- |
| `generated_1fc44ac2bf82` · jazz | Estimated target. Promoted and undone in an isolated browser. The model pair's original reconstruction rejection remains attached to the experimental layer. | Correlation 0.621 with the searched Other component, highest correlation with another stem 0.047. |
| `generated_3c72db6a5e55` · jazz | Estimated target. Promoted and undone independently. The original rejected pair and all input WAVs remain available. | Correlation 0.574 with the searched component, highest correlation with another stem 0.039. |
| Controlled CC0 mix | The established saxophone target and its residual are already in the shared catalog. The same Review as layer panel opens the evidence. | Individually labelled input stems. Prior milestone measured 8.19 dB saxophone SI-SDR. |
| Archived jazz fixture | Estimated target stays audition-only. The returned residual stays audition-only. | Target correlation 0.985 with the searched input, close enough to flag duplication. The residual is effectively silent. |
| Cached flute search | Readable signal outcome and synchronized review shown in Chrome. | The same source and overlap checks apply regardless of the requested instrument. |

For the two reviewed jazz candidates, the app derived a matching complement from the exact current source stem and committed both replacements together. The measured reconstruction error was zero at the saved PCM precision for both test pairs at unity gain and original alignment. Changing layer gain, timing or solo state deliberately changes that sum. The UI labels reviewed layers experimental and exposes the original quality failure. Combine sees the same candidate and keeps unaffected selections. Preview and prior recipe assets remain on disk after undo. Later edits that still depend on a reviewed replacement may need to be undone first. [Paired WAVs](../../data/layer-workflow-evidence/listen.html)

## Independent candidate

The one approved test requested solo felt piano for the existing electronic reference at roughly 117.5 BPM, E minor. It sent text only and returned a decoded 15.000 s WAV in 13.185 s. The candidate had 0.0036 zero-lag correlation with the original. Both audio files estimated at 117.45 BPM and E minor. The candidate's first tracked beat was 0.070 s and the original's was 0.209 s. Beats are estimates. These numbers support auditioning a +0.139 s offset, with no verified downbeat or phrase alignment. Playback, Unmask, mute, level control and offset were verified in the app. The real candidate was left for listening review. Successful generation used eight credits, US$0.08 at the published rate. [Provider pricing](https://docs.stability.ai/pricing)

The app has separate request modes for text-only candidates and conditioned full mixes. It guards against adding a duplicate waveform, records the reviewer decision, and publishes an accepted candidate with provenance into the shared catalog. The latter path was exercised with an independently generated synthetic signal and then undone. The full-mix path retains separate preview, save and discard. Audio-conditioned jobs disclose upload and charge before sending. Voice notes are selectable as sources. There is no claim that the generated accompaniment tracks a voice’s melody or timing.

## Exact values, voice, and verification

The provider documents a numeric duration of 1–380 seconds. JamJar accepts those endpoints and up to three decimal places, plus a local batch cap of 20 instead of silently clipping a request. The exact values and returned WAV durations are retained. New typed targets follow the reference into Combine and descendants unless overridden. Legacy drafts retain their prior one-pass behaviour. Verified three requested references at 4.125 s through the mocked generation API and an actual local mix saved at 4.125 s within one sample at 44.1 kHz. The browser separately checked that 3 and 12.345 s survive a failed batch and reload. No historical tracks appeared in that failed result. [Stable Audio’s duration schema](https://docs.stability.ai/api-reference/stable-audio/text-to-audio)

Cached same-prompt jazz takes share estimated F major and 99.38 BPM but their first tracked beats differ by 0.604 s. The cached rock takes differ in estimated tempo (143.55 and 152.00 BPM) and key (C major and E major). No live repeat batch was made. The findings are consistent with using a shared prompt as guidance and checking compatibility by listening.

Voice capture supports start, stop, replay, discard, save and an upload fallback. The original bytes and a separate decoded playback representation are stored locally. Save rejects invalid content, audio above 20 MB or 90 s, and sub-quarter-second clips. Chrome tested recording with a fake microphone, then saved and played the resulting layer in Combine. The backend tested uploaded bytes against the retrieved original.

The frontend build, 16 Chrome tests, 27 backend tests and five audio-environment tests passed. One NumPy check from the minimal backend suite ran in the audio environment. Chrome started playback on 26 comparison WAVs. Human identity and musical-quality judgments remain open. Desktop and mobile screenshots cover first mount, settle, navigation and reload with a 300 ms stylesheet delay. A long native Add Instrument selector initially overflowed on a narrow screen and was corrected. [Desktop first paint](../../data/layer-workflow-evidence/1440-initial.png) · [Mobile after reload](../../data/layer-workflow-evidence/390-reload.png) · [Mobile Add Instrument](../../data/layer-workflow-evidence/390-instrument.png)

To inspect the pre-milestone version, use `git show 2d2514f:backend/layers.py` or make a separate checkout at `2d2514f`. Keep `data/`, recordings, browser storage and the local environment in place.
