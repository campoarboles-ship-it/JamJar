# Controlled CC0 comparison

Real instrument samples from Versilian VCSL (tenor saxophone), VSCO 2 CE (flute), and Meta Open Sound (nylon acoustic guitar). Exact URLs, source hashes and processing are in sources.json; original recordings and CC0 licences are retained in sources/. This is a sampled arrangement using repetition and resampling, not a natural ensemble performance. Each mixed stem has RMS 0.08, lasts 15 seconds at 48 kHz mono, and sums to mix.wav within float rounding (maximum error 5.96e-8). Mix peak 0.516, no clipping. Equal RMS does not guarantee equal perceived loudness; manual listening is still required.

Ground truth: saxophone_truth.wav, flute_truth.wav, guitar_truth.wav. Each instrument folder contains target.wav and residual.wav. All six outputs passed FFmpeg full decode. Existing experiment files were not overwritten.

SAM Small FP16 MLX, seed 42, midpoint 16 steps, chunk size 50. No anchors or reranking. Inference: saxophone 14.90 s, flute 14.12 s, guitar 14.28 s. Peak Metal allocation 4.59 GB. Offline model cache only.

| Target | SI-SDR dB | Linear reference gains: sax / flute / guitar |
|---|---:|---|
| Saxophone | -0.14 | 0.932 / 0.928 / 0.010 |
| Flute | 2.50 | 0.491 / 0.911 / -0.0004 |
| Guitar | 5.17 | 0.280 / 0.001 / 0.904 |

SI-SDR is measured at zero lag against the exact mixed stem, without gain normalization of outputs. Reference gains are joint least-squares waveform projections, not percentages of perceptual purity. All three targets preserve substantial matching waveform content. Saxophone carries almost equal flute contamination; flute carries substantial saxophone; guitar is best but carries saxophone. Artifacts are included in SI-SDR error, but audible artifact severity is not established without listening. These observations support a future Base comparison on this same fixture, not an assumption that Base will improve. No Base download occurred. A guitar-removal cascade alone may not resolve the dominant wind-to-wind confusion.
