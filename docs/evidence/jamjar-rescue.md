# JamJar rescue checks

Baseline `74e5a048eaef3371f13a362a69a87f5a0d8ecd56`. Existing branch and audio were preserved. The local checkpoint, exact WAV comparisons, settings, hashes, timing traces and listening page are in `data/jamjar-rescue/`.

## SAM

The reported run `5c4cdfc8654631981b63_a5291709` on `generated_05d9ac8c7dd9` used Demucs Other at −18.79 dBFS. Its target was −94.28 dBFS. The remainder was −24.52 dBFS and had 0.771 waveform correlation with Other, compared to 0.130 with guitar and below 0.04 with each of drums, bass, piano and vocals. The user heard saxophone in the remainder. The available measurements trace that material to Other and do not establish whether Other is predominantly saxophone. Keep it labelled mixed background audio.

The single materially different trial used the full 20-second original before the user restricted new searches to Demucs Other. It ran offline with SAM Audio Base FP16 MLX, the prompt “saxophone”, explicit seed 42, midpoint solver with a 0.0625 step and decode chunk size 50. It took 30.09 seconds of inference, 32.13 seconds total. The target was −28.07 dBFS and the remainder −21.37 dBFS. The target correlated 0.946 with the existing Demucs bass and 0.010 with Demucs Other, so it cannot be added as an independent saxophone. The target and remainder reconstructed the original with 63.1% relative RMS error. A common gain correction still left 58.1% error. The outputs are offline auditions only.

New app searches now resolve the saved Demucs Other asset. An automatic split can replace that asset once. After replacement, any manual follow-up searches the same archived Demucs Other, and its outputs remain auditions until explicitly selected. Original and dedicated-stem requests are rejected. Historical auditions and one-click layer use are preserved. New targets that closely match a dedicated active layer are rejected before automatic publication and checked again on a manual add. Verified the guard against the actual bass-like diagnostic target. No further SAM runs were made after the input restriction.

## Add Instrument

Normal requests still send text-to-audio with `source=None`. The provider does not receive the selected WAV. JamJar measures timing locally and includes the source's closing phrase or endpoint in the text instruction. The prior audio-conditioned WAV was a shortened transformed mix and failed safe separation. No transformed mix is offered as an instrument layer.

| Saved pair | Source active range | Candidate active range | Manual onset alignment | Result |
| --- | --- | --- | --- | --- |
| Voice + piano | 0.38–10.40 s | 0.00–3.90 s | +0.38 s | The piano still falls quiet 6.12 s early. The UI and API require explicit partial-layer saving. |
| Soundtrack + trumpet | 0.00–19.08 s | 0.04–18.88 s | −0.04 s | Starts align and 0.24 s of source ending remains uncovered. Musical fit is still unverified. |

Validated both source hashes and candidate hashes against the archived records. Low waveform similarity to the source (0.027 for piano and below 0.001 for trumpet) gives no indication of near-duplication. It cannot establish instrument identity or absence of bleed. Scheduled both start orders in Chrome against both pairs. Unmask kept the clock moving with no new starts or stops. The +139 ms offset and seek positions matched in both orders. WAVs rendered before and after the onset adjustment matched expected samples and levels exactly. Human listening remains necessary to assess timbre, bleed and phrase coherence.

The frontend build, 18 focused backend tests, 4 audio tests and 8 focused browser tests passed. No paid calls, no new Demucs runs and one offline SAM inference.
