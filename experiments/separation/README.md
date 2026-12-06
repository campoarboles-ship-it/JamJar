# Resona Step 2B — local instrument separation

The pretrained Demucs 4.0.1 `htdemucs_6s` checkpoint produced six estimates from each Step 2A WAV. Open [the acoustic stems](runs/acoustic/) or [the electronic stems](runs/electronic/) to audition an instrument. Each folder also contains the unity-gain sum, `recombined.wav`, and a JSON report with the input hash, model hash, stem hashes, measurements, and settings. The locally generated files are Git-ignored.

| CPU measurement | Acoustic | Electronic |
| --- | ---: | ---: |
| Inference | 5.91 s | 5.93 s |
| Load model, read input, separate, write and check outputs¹ | 6.18 s | 6.18 s |
| Peak resident process memory | 1.58 GiB | 1.64 GiB |
| Sum vs original, waveform correlation | 0.99724 | 0.99787 |
| Sum vs original, signal-to-error ratio | 22.56 dB | 23.45 dB |
| Cross-correlation peak lag, left / right | 0 / 0 samples | 0 / 0 samples |

¹ From inside Python, excluding interpreter startup, library imports and initial downloads. Each clip ran in a separate process on an Apple M4 with 10 CPU cores and 24 GB unified memory. Each used four PyTorch CPU threads and processed one chunk at a time. These measurements apply to sequential 15-second clips.

All twelve stems and both recombinations passed full FFmpeg decode. Every stem starts at the common file origin and contains 661,500 stereo frames at 44.1 kHz. The separator preserves its sample timeline through chunk overlap and cropping. Files use 32-bit float WAV so independent gain changes and integer clipping do not affect the comparison. The recombination sums the saved stems directly, with no correction from the original. The originals' SHA-256 hashes still match Step 2A.

## What landed in each stem

Values below are RMS levels in dB relative to the corresponding original mix. They describe how much signal the model assigned to each output. Individual-stem accuracy requires independent reference tracks or listening judgments.

| Estimated instrument | Acoustic | Electronic |
| --- | ---: | ---: |
| Guitar | −2.49 | −23.93 |
| Piano | −10.92 | −62.66 |
| Bass | −8.07 | −5.42 |
| Drums | −58.43 | −4.39 |
| Other | −60.30 | −5.48 |
| Vocals | −62.36 | −39.03 |

The acoustic clip puts the most signal into guitar, with distinct lower-level piano and bass outputs. Drums, vocals and other all sit at least 58 dB below the mix. The electronic clip puts most signal into drums, bass and other. Almost 99% of its bass power is below 200 Hz, compared with only 0.2% for other. The latter is the candidate for the ambient synth layer. The electronic guitar output carries some material even though the prompt called for synths. The source recording would need to be heard alongside this output to judge what the model assigned there. Piano separation deserves particular scrutiny because the model authors report bleed on that output. [Demucs model notes](https://github.com/facebookresearch/demucs)

### Independent instrument check and MVP decision

Apple Sound Analysis v1 classified the exported WAVs locally over nine windows per stem. Its average scores for the acoustic guitar and piano labels were 0.80 and 0.62 on their respective stems. On the electronic clip, the drum stem received a 0.46 percussion score, while the bass and other stems received synthesizer scores of 0.73 and 0.62. The quieter electronic guitar output also drew keyboard/synth labels, consistent with some synth spill. Scores describe recognition confidence. The inputs have no isolated reference tracks for measuring per-instrument bleed, and a human solo/mute listening test remains open.

Use six-source extraction for auditioning, muting and trying combinations in the MVP. Treat individual instruments as estimates and let the musician audition them before reuse. The strongest evidence here is for the acoustic guitar, the electronic rhythm section and the synth material grouped in other. The piano output contains identifiable piano, with its isolation quality still open.

## Reproduce with the local checkpoint

Install the tested dependencies in a separate environment, working from the project root. The model download is needed once.

```zsh
cd experiments/separation
python3.11 -m venv .venv
.venv/bin/pip install demucs==4.0.1 torch==2.7.1 torchaudio==2.7.1 soundfile==0.14.0 scipy==1.17.1
mkdir -p .models
curl --fail --location --output .models/5c90dfd2-34c22ccb.th https://dl.fbaipublicfiles.com/demucs/hybrid_transformer/5c90dfd2-34c22ccb.th
.venv/bin/python separate.py ../outputs/20261205T161254Z_05500f65/sound_1_35ce2da4.wav runs/repeat-acoustic
.venv/bin/python separate.py ../outputs/20261205T161321Z_15160f12/sound_2_a7546e50.wav runs/repeat-electronic
```

Choose a fresh output folder for each invocation. The script verifies the checkpoint digest before loading the weights. It runs inference on local files and uses a fixed single pass with 25% overlap.
