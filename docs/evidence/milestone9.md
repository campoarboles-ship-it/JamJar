# Milestone 9 · Combine review

JamJar shows a compact current recipe and a separate applied recipe. The applied recipe identifies the parents, estimate confidence, timing and harmony leaders, tempo and pitch changes, offsets, gain, residual caveats, and repeat metadata. Preflight points to actions such as auditioning without the residual or correcting the region. Reset restores the suggested layers and default settings. The sidebar shows Milestone 9. Generated, fixture, mixed, and simulated provenance use distinct labels.

The new transparent PNG keeps the supplied 2002 × 786 artwork. A deterministic conversion removes the neutral white and gray matte and reconstructs partially covered edge pixels. The opaque ink retains its original colors. Desktop and 375 px Chrome checks confirmed transparency, proportions, and rendering on light and dark backgrounds. The original plum tagline has lower contrast against dark charcoal. The app displays the mark on its existing light sidebar.

## Cached before and after

All nine cached Milestone 8 cases were re-rendered from the saved input paths and recipe. Original and stem hashes and all nine previous mixes were verified. Eight one-pass PCM renders matched exactly. The explicit repeat rendered to 15 seconds, with the same 0.95 peak. Its four-second period now stays four seconds across all three joins. Milestone 8 subtracted about 25 ms per join and reached its third join at 11.925 rather than 12.000 seconds. The drum track’s explicit 0.35-second delay remains relative to those joins.

The crossfade now uses adjacent audio to bridge that boundary. When an earlier 25 ms is available, the crossfade ends at the boundary to retain the new attack at the repeat start. Otherwise it uses the outgoing continuation for the first 25 ms of the new cycle. Both approaches keep the selected period and apply the same schedule to all synchronized ingredients. JamJar offers a one-pass excerpt if a region is too short or lacks the neighboring audio needed for a crossfade. No automatic phrase detector was added. The peak sample step in the 60 ms comparison window stayed at .071 for guitar and .240 for drums. This metric is sensitive to natural transients and supplies no listening verdict about clicks or repeated hits.

| Pair | What the available evidence supports |
| --- | --- |
| Rock guitar and drums | 129.2 BPM in both sources, first tracked beats about one beat apart. Groove and phrase placement remain uncertain. |
| Rock guitar and bass, guitar and guitar, and bass with uncertain guitar key | Pitch stays unchanged. Low-confidence keys, overlapping pitched material and differing performances can all contribute to mismatch. |
| Multiple rock instruments | Same-source offsets and gain remain grouped. Stacked parts from different performances still need audition. |
| Jazz piano and bass | Bass still uses the existing 1.048× stretch. The key estimate did not justify shifting pitch. |
| Jazz guitar and residual | Mixed residual can duplicate material. Major/minor and tempo-limit warnings remain. |
| Cross-genre rock guitar and jazz drums | Existing 0.909× guitar stretch remains. A timing correction cannot establish a compatible groove, and attack artifacts require listening. |
| Explicit repeated rock excerpt | Loop period is corrected. Audible join quality and repeated drum attacks remain open. |

[Nine before/after listening pairs](../../data/milestone9/listen.html) and [render recipes and measurements](../../data/milestone9/report.json). Objective improvement is confined to repeat timing. Human listening remains pending for any audible improvement or judgment that individual sources cannot be matched. All nine cases peak below full scale, and no silent or wrong stem was substituted. Warm render times were approximately 0.04–0.13 seconds on this machine. The first render took about 1.97 seconds including analysis startup.

## Duration and validation

The local workspace retains a duration field used when opening future generation and Combine workflows. Full duration and batch customization UI is deferred. New generations record requested duration. New batches append to prior results. Combine accepts an explicit target or inherits a saved combination’s target before falling back to workspace duration. For conflicting saved targets, a saved timing leader takes precedence, followed by the first saved mix in stable reference-ID order. Recipe and lineage retain target and actual duration, selected regions, repeat period, crossfade and offsets.

Baseline backend, audio and all four browser journeys passed before editing. Final checks cover alpha and artwork at two widths, the Milestone 9 label, source provenance, stale previews, synchronized Play/Unmask and independent Desync, loop-period and join continuity, exact 12- and 15-second outputs, no-context fallback, recipe inheritance and saved repeat metadata. The build, tests and cached comparison ran locally. Zero Stability calls, zero credits spent, and zero new Demucs or SAM runs.
