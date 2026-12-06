# JamJar musical-fit milestone

6 December 2026. Baseline `0f8b44f71d1efa185269def96563bbee00afc38f` on `codex/jamjar-audition-export`. App regression checks used an isolated copy of the catalog and separated audio. Playback comparisons and provider reports are local under `data/musical-fit-audit/`. The voice recording, generated media, provider IDs and secrets are kept out of Git.

## Voice and piano

The user approved one audio-to-audio request for the exact 10.48-second, 924,562-byte saved voice WAV. Stability AI received that WAV and a soft felt piano instruction at strength 0.35 with a 10.48-second target. The text-only reference was a previously saved piano request for the same voice checksum using source-derived lead-in guidance. The approved upload returned a 10.00-second full mix in 13.49 seconds. [Audio-to-audio reference](https://docs.stability.ai/api-reference/stable-audio/audio-to-audio)

| Clip | Duration | First sustained activity | Last sustained activity |
| --- | ---: | ---: | ---: |
| Original voice | 10.48 s | 0.38 s | 10.40 s |
| Saved text-only candidate | 10.00 s | 0.00 s | 3.90 s |
| Conditioned full mix | 10.00 s | 0.40 s | 10.00 s |

The conditioned mix has an approximately zero-lag component related to the source. Retention remains uncertain. The returned mix ended 0.48 seconds before the source timeline. The lower quartile of 20 active half-second windows had 0.727 waveform correlation after global alignment, below the 0.90 subtraction gate. Loud accompaniment and altered vocal content can both affect this measure. The offline candidate derivation estimates a single delay and per-channel gain, and subtracts the aligned original only if duration and consistency checks pass. It recovered a known independent signal in a synthetic test and rejected missing or insufficient added audio. The real conditioned output was rejected and remains a comparison mix only. Add Instrument retains the separate text-only candidate flow with manual acceptance.

Chrome checked both start orders on the same voice and piano. With a +139 ms offset, both clocks scheduled the same relative starts and Unmask added zero starts or stops. Pause and Resume retained position. A seek to 1.400 s scheduled the piano at 1.261 s. The WAV render used the same offset and relative levels. Human assessment of piano presence, voice bleed and phrase fit is pending. Listen to the source, text-only overlay and conditioned full mix in the local comparison page.

## Combination regression

Four saved recipes re-rendered byte-for-byte against both the prior `2b1ac03` renderer and the current renderer and agreed with their archived WAVs, using the original layer IDs, mode, timing and harmonic settings. The recent rock renders use the same two sources with different ingredients and repeat settings. The older comparison uses separate drums and guitar and a saved key correction.

| Saved render | Inputs and settings | Observed constraints |
| --- | --- | --- |
| `d03971d11578f8622d04b575` | Recent rock pair, SAM remainder and bass, Balanced, zero offsets, repeat, 20.00 s | 161.50 vs 107.67 BPM. The closest tempo interpretation needed 25% adaptation. Balanced allows 15%, so no stretch was applied. One repeat. A SAM remainder may contain several instruments. |
| `fd4f4c84cf6b96946ebc09fb` | Same originals, drums and bass, Balanced, zero offsets, one pass, 19.93 s | Same tempo gap with narrower stems. Low-confidence second key estimate. No repeat. |
| `9b4304025dcbd9b296fc2352` | Earlier 20 s rock pair, seven layers including two drum tracks, a background remainder and accepted strings | 151.999 and 135.999 BPM. The renderer sped up the second drum track by 11.8%. Listen for competing grooves, added strings and the repeat seam. |
| `a9e8e9e1d0cf91e892114dfd` | Older drums and guitar, Balanced, zero offsets, one pass, key correction | 123.05 and 117.45 BPM. The guitar was sped up by 4.76%. No repeat or pitch shift. |

The combined warning now calls out substantial groove mismatch, multiple drum layers and broad SAM audio before rendering. A short one-pass option removes a repeat seam from the audition and keeps all source and manual alignment controls. Six-second comparisons were rendered on both new recipes and the older pair. A shorter preview is a diagnostic choice. Improved musical quality remains unverified by listening.

## Coordinated batch

The user approved two independent and two coordinated text-only results, all requested at 15 seconds. Both arms used the same brief and paired seeds. The coordinated prompts shared 100 BPM, A minor, 4/4, a steady groove and a tonic-led motif. The variants used different arrangement emphasis. Four distinct WAVs and each 6-second one-pass full-mix combination are retained for listening.

| Arm | Provider times | Estimated tempos | Estimated keys | Applied stretch |
| --- | --- | --- | --- | --- |
| Independent | 14.29 s and 12.69 s | 129.20 and 117.45 BPM | G major and E minor | Second track +10% |
| Coordinated | 13.20 s and 12.68 s | 99.38 and 99.38 BPM | A minor and A major, latter at low confidence | None |

In this single comparison, the measured tempo spread went from 11.75 to 0 BPM without extra requests. Key mode, groove, phrasing, arrangement and audible distinctness still need listening. The app now applies the coordination strategy by default for multi-song requests; `JAMJAR_COORDINATED_BATCH=0` disables it. For a requested BPM range, each song receives the same midpoint target within that range. It records each actual prompt separately from the displayed creative brief, respects the requested count and duration, and retains partial results. The pilot used the ordinary text-to-audio endpoint and kept the exact provider results, including request IDs and timings, locally. [Text-to-audio reference](https://docs.stability.ai/api-reference/stable-audio/text-to-audio)

## Export and visual verification

Moodboard exposes byte-preserving original WAV downloads and an optional ZIP of cached usable layers. Export groups selected references into clearly numbered folders with individual manifests and a complete archive manifest. Missing timing estimates are left blank. Exports never trigger source separation. Rejected and silent diagnostics are excluded, and experimental selections retain their labels, provenance and known quality. Layers that need conversion are resampled or trimmed/padded to the original sample rate and frame count.

The exported rock pair preserved both original SHA-256 hashes. Each folder held five existing usable layers and the original, each 882,000 frames at 44.1 kHz with the same start point. The old combination ZIP preserved 609,030 frames per WAV, with the sum of aligned layers within one 16-bit sample step of the mix. Ableton Live was unavailable locally. Alignment was verified by decoding the exported files as separate tracks. [Ableton stem import instructions](https://help.ableton.com/hc/en-us/articles/360000843404-Importing-and-exporting-stems)

Chrome verified desktop and 390 px layouts across the workspace. The visual check exposed a Music Layers width issue caused by long search-source names and waveform bars overflowing their container. Both now fit the narrow panel. Colour samples were consistent across first render, navigation and reload with a 300 ms theme delay. The reported intermittent colour flash did not reproduce. The brand logo and palette were retained.

## Reported saxophone left in the remainder

Matched the screenshot to the already selected remainder of `generated_05d9ac8c7dd9`, SAM run `5c4cdfc8654631981b63_a5291709`. The exact input was `data/separated/generated_05d9ac8c7dd9/e22d372342e0649dfd3d_73434e18/other.wav` with SHA-256 `fa046f3e8735b9cc255d51a49cadd9b48bac7e0a94702ef1970b62d1ec612d6c`. The prompt was “saxophone”. It was a fresh SAM Audio Base FP16 MLX inference with seed 42, explicit keyed noise, midpoint solver at step size 0.0625 and decode chunk size 50. Its inference took 28.96 seconds.

| Clip | Duration | Sample rate | Mono RMS |
| --- | ---: | ---: | ---: |
| Demucs Other / Search input | 20.00 s | 44.1 kHz | −18.79 dBFS |
| Estimated target | 20.00 s | 48 kHz | −94.28 dBFS |
| Remaining audio | 20.00 s | 48 kHz | −24.52 dBFS |
| Alternate target | 20.00 s | 48 kHz | −91.96 dBFS |
| Alternate remaining audio | 20.00 s | 48 kHz | −24.45 dBFS |

Waveform comparisons use mono audio at 16 kHz. The original remainder correlated 0.771 with the search input at zero lag. Matching gain still leaves 63.7% relative RMS error, so it is related mixed audio and is audibly identified as carrying saxophone by the user. It is a changed signal. Of the cached Demucs stems, Other matches the remainder best, followed by guitar at 0.130; drums, bass, piano and vocals each had correlation below 0.04. This places the reported sound in the Other-derived audio and cannot rule out leakage in another stem. All six Demucs stems and both result pairs are on the local listening page. Piano and saxophone identity were not independently established by listening.

One bounded alternate used “lead saxophone melody” on the exact same Demucs Other input, model and settings. It was fresh and ran offline. Inference took 31.77 seconds, 34.22 seconds total, with 5.90 GB peak Metal allocation. The target remained effectively empty, had correlation 0.000019 with the original remainder and had absolute correlation below 0.0022 with every active layer. That level is too weak to judge bleed or accept as useful audio. The new remainder matched the former remainder at 0.99957 correlation, and reconstruction relative RMS error changed from 0.686 to 0.682. The alternate produced no usable improvement, and it did not modify the published arrangement.

The generic signal gate now rejects a weak target with a near-unchanged residual even when its target amplitude clears the earlier small-energy threshold. Retained older rejections still display correctly. Browser and backend checks block adding the negligible target, retain the three players and label an added remainder as mixed background audio. Regression cases cover three instrument labels, an empty target with a preserved mix, and a positive controlled split. In the separate positive check using the existing CC0 recorded saxophone, flute and guitar ground truth, each proper target passed, its waveform gain in the expected remainder was below 5e-10 and relative reconstruction error was below 1.2e-7. These positive fixtures establish the gate mechanics. They do not prove semantic instrument recognition.

## Tests and usage

- Frontend production build and 18 Chrome Playwright checks, including original WAV and multi-reference ZIP, two exact SAM jazz additions, saved combination export, voice recording, synced audition and mocked generation.
- 34 API/backend tests with two signal tests handled by the existing audio environment. Seven tests passed in the audio environment, including source subtraction, render loop, pitch and quality gates.
- Local clock trace, independent WAV re-import and SHA-256 comparisons, four byte-identical renderer comparisons, and visual screenshots from both widths.
- Five successful Stable Audio 3 requests, one conditioned and four text-only. Total 40 credits at the listed rate of $0.40. There were zero additional generation requests, one SAM Base inference for the reported source, zero new Demucs runs and no model downloads. [Stability pricing](https://docs.stability.ai/pricing)
