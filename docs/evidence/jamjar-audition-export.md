# JamJar audition and export milestone

6 December 2026 · Baseline `2b1ac03` on `codex/jamjar-layer-workflow`. Browser tests use a separate copy of the local catalog and cached audio. There were zero paid Stability AI calls, zero credits spent and zero new SAM or Demucs runs.

## Exact SAM audio

The Search input, Estimated target and Remaining audio players and their Add buttons resolve the same archived WAV. JamJar validates decoded duration and signal level, then checks the checksum and writes an immutable copy if that signal is not active already. A search input may already be the active Background / Other, in which case the existing layer satisfies the Add action. Target and remaining audio replace the related active component and disclose the original signal check in their details. For a search on the original or an older component whose place in the current split cannot be established, JamJar replaces the conservative source group and retains independent accompaniment. Restore previous arrangement reinstates earlier layer references. Saved rendered recipes retain their own layer files.

Chrome exercised the three exact-file choices on both reconstructed jazz tracks. The SHA-256 and returned bytes matched before and after Add. Duplicate submissions preserved the catalog revision. The added residual replaced Background / Other, survived reload, could be renamed, played concurrently with other layers and appeared in Combine. Undo restored the original active layer set. The original source bytes were unchanged. The API rejects missing, zero-frame, effectively silent and sub-second WAVs that would display as 0:00.

| Jazz reference | Cached SAM run | Original SHA-256 |
|---|---|---|
| `generated_1fc44ac2bf82` | `57561023fecab7672f14_4db6c703` | `c6b549e086aa8a3a87e5b14ea05cc5096f35272fbce8e6deadb62fff24b31dc1` |
| `generated_3c72db6a5e55` | `04c4a413e841632f804b_690ddd7e` | `3d3b2e032764fb988609e842aedcae9d3dffb6a33da9fd81991387a308b2d510` |

## Accompaniment timing and fit

Before the transport change, native Chrome Web Audio logs showed the same +139 ms scheduling difference for the same voice note and piano candidate in both start orders. Unmask only changed gain and the playhead advanced from about 0.49 s to 0.66–0.67 s. Pausing and pressing Play restarted at zero in either direction because there was no Resume action. The order-dependent scheduling failure did not reproduce. After the change, Resume continued from the paused position, 1.400 s seek scheduled the source at 1.400 s and candidate at 1.261 s with the +139 ms setting, and a changed offset rescheduled only the candidate. The live audition and local WAV render use the same offset sign, levels, mutes and source duration. WAVs rendered at +139 ms, −200 ms and +360 ms matched the expected 44.1 kHz sample positions and relative levels exactly.

| Existing pair | Source and candidate durations | First sustained activity | Last sustained activity | Timing and key estimates |
|---|---|---|---|---|
| Saved voice note + piano | 10.48 s and 10.00 s | 0.38 s and 0.02 s | 10.40 s and 5.28 s | Try +360 ms for the first attack. Voice tempo and key were left unknown. |
| 20 s soundtrack + trumpet | 20.00 s each | 0.00 s and 0.04 s | 19.08 s and 18.88 s | Try −40 ms for the first attack. Librosa estimated 152 and 76 BPM with F major for both. The tempo relationship is consistent with a half-time ambiguity. |

The onset estimate uses sustained 20 ms RMS windows. It measures audible activity and gives one optional offset. It cannot validate downbeats, phrase boundaries, instrument isolation, or musical call and response. The voice candidate runs out of measurable activity well before the voice finishes. Human listening and the musical improvement from the revised prompts remain unverified. Local comparison renders are in `data/audition-milestone/`.

The generation prompt now asks for dry, sparse accompaniment and uses reliable source tempo/key estimates for music and measured lead-in where applicable. The request sends text only. Candidate validation can reject silence or near-duplication, and the user still confirms requested instrumentation and fit before adding a layer. Existing transformed outputs and their original lineage remain available through the catalog. The new-generation mode and prominent audition path are dedicated to independent candidates.

## Visual checks

Chrome at 1440 px with light system appearance and 390 px with dark system appearance showed consistent first-paint and settled Creative Brief colours across initial load, navigation and reload. The test delayed the theme by 300 ms and sampled nine snapshots per width. The intermittent flash did not reproduce under this check. Initial, settled, reload, SAM buttons and Add Instrument screenshots are in `data/audition-milestone/`. The transparent logo and existing brand tokens are retained.

## Aligned WAV export

The ZIP includes the existing rendered mix and each already aligned ingredient as separate WAVs. Its manifest records the common zero point, sample rate, duration, source names, input SHA-256, estimated tempo, offsets, crop, loop, time ratio and pitch shift. Import the WAVs on separate tracks at the same zero point with automatic warping off. Use the mix as a muted reference while hearing the individual tracks. [Ableton's stem import instructions](https://help.ableton.com/hc/en-us/articles/360000843404-Importing-and-exporting-stems)

The local checker decoded the example ZIP as separate tracks at zero. Both stereo stems and the mix contain exactly 609,030 frames at 44.1 kHz. Stem summing at unity gain differed from the saved PCM16 mix by at most 0.00003053 full scale, within one PCM16 step. Ableton Live import was not run on this Mac.

## Checks

- `npm --prefix frontend run build`
- `backend/.venv/bin/python -m unittest backend.test_layer_workflow backend.test_repair backend.test_milestone4 backend.test_milestone41 backend.test_milestone5 backend.test_milestone6 backend.test_milestone7 backend.test_milestone8 backend.test_milestone9 backend.test_milestone10` against isolated data
- `backend/.combine-venv/bin/python -m unittest backend.test_combine_audio backend.test_milestone41`, including the NumPy-only signal gate skipped by the API environment
- Chrome Playwright suite against the isolated frontend/backend, with cached reference WAVs and mocked provider submissions
- Native Chrome AudioBufferSourceNode scheduling trace, local WAV re-import and screenshot checks
