# JamJar — product specification

Milestone 9 uses the supplied logo’s transparent PNG derivative at `frontend/public/brand/jamjar-logo-transparent.png`. Combine displays the applied recipe and supports repeat crossfades that preserve the selected period. Saved recipes retain target and actual duration.

Milestone 7 adds compatibility review before rendering, user key/mode correction and optional original-pitch preservation. Uncertain beat/downbeat, harmony and residual quality are disclosed; corrections invalidate prior previews. Musical quality still requires human review.

Milestone 6 adds user-correctable timing/harmony leaders, BPM interpretation, start offsets and loopable regions without a DAW timeline. Ingredient suggestions are editable and explained. Old previews become explicitly outdated after recipe edits. Musical compatibility remains uncertain; saved creations preserve requested and applied recipes.

Milestone 5 implements selected-layer combination from 2+ saved references, annotation-led suggestions, Keep close/Balanced/Creative adaptation, preview and explicit save with reusable lineage. This is transformation and mixing of existing audio. Full-mix recreation, Voice, Add Instrument and export remain future scope. Human review must assess musical compatibility; automatic harmony estimates are uncertain.

Milestone 4.1 refinement (2026-12-05): opening Music Layers automatically discovers standard Demucs stems and treats `other` as unresolved Background / Other. The original generation prompt is the first candidate source, followed by user annotation; deterministic normalization identifies plausible missing instruments and skips meaningful standard stems. Up to two SAM Base searches may peel the current residual, with signal-only quality gates and immutable cached lineage. Prompt mentions remain evidence for a search, not proof of an audible instrument. Manual custom extraction remains available.

Milestone 4 refinement (2026-12-05): neutral IDEA identifiers replace decorative sound labels; short inspiration phrases append without replacing user text. Music Layers now uses cached Demucs htdemucs_6s and optional requested SAM Base FP16 MLX extraction, with one synchronized Web Audio transport. Quiet stems may be revealed; custom targets/residuals begin muted for audition. Generation supports 2/5/10/20 with a maximum of two simultaneous operations. The full nine-workflow vision below remains unchanged; layer-version saving and cross-reference combination are deferred.

**Current brand and Milestone 3:** JamJar — "unseal your sound." Official logo: `frontend/public/brand/jamjar-logo.png`. Creative Brief → server-side Stable Audio generation → Sound Discovery → Moodboard is implemented, with `/?demo=1` retained for fixture-only rehearsal.

**Status:** approved product specification; Milestones 1–3 implemented as a local hackathon demo. Separation, combination and later product integrations remain deferred.  
**Date:** 2026-12-05.  
**Authority:** the nine workflows, named stack, visual direction, and preservation rules below come from the user. The user approved this specification and architecture on 2026-12-05. Full product scope is retained; delivery prioritizes core audio before advanced infrastructure.

The app is named **JamJar** (renamed on 2026-12-05). The supplied logo is stored at `frontend/public/brand/jamjar-logo.png`. Advanced recovery, concurrency protection, and database revision mechanisms are deferred for the hackathon; audio preservation, lineage, security, and capability honesty still apply.

## Product intent

Help musicians and creative teams turn a natural-language vision into a collection of musical possibilities, annotate what they love, combine ideas, and develop a reusable pre-production sketch. The central artifact is a persistent moodboard whose sounds can lead to further creations without losing their origins.

Success means a user can move from a written vision to an exported sketch and creative brief, inspect every creation's parents, and return to earlier sources and versions at any time.

## Scope and assumptions

- Initial operating scope: one user, one local FastAPI service, multiple locally saved projects, and an internet connection for Stable Audio generation. This is a proposed delivery scope, not a restriction on the long-term product.
- All nine workflows remain in the release plan. Incremental milestones may demonstrate subsets but must not be called the complete product.
- Local project history must survive a browser reload and backend restart. Cross-device sync, accounts, collaboration, billing, and public hosting are outside the initial proposal.
- No full arrangement timeline, piano roll, plugin hosting, notation editor, or professional mastering suite is planned. Music Layers remains an approachable collection of synchronized parts.
- Browser local storage holds preferences and recoverable drafts. SQLite plus backend-managed audio files hold the project of record.
- Natural-language text is retained verbatim. The proposed stack has no separate language model for interpreting annotations; initially use explicit user selection and prompt composition. Any semantic interpretation beyond proven capabilities needs a separate proposal.

## Design baseline

The user has specified a premium minimalist creative workspace with charcoal navigation, plum, magenta, pink and coral accents, waveform cards, and instrument icons. This direction is fixed unless the user approves a change. Detailed final screens, exact colors, typography, dimensions, and responsive layouts have not been supplied; they must not be represented as already approved.

Proposed navigation exposes Discover, Moodboard, Music Layers, Voice & Melody, and Project. Creative vision begins the Discover flow; Combine and Add Instrument are contextual actions. The moodboard remains one project-wide collection accessible throughout these views. The exact navigation arrangement is subject to design review.

Keep sound cards spacious, annotations readable, and primary creative actions obvious. Waveforms represent the actual audio when available; placeholders are visually distinct. Provide keyboard operation, visible focus, accessible button names, text equivalents for icon actions, non-color status cues, and reduced-motion support. Do not autoplay on page load.

## Vocabulary and trust

| Term | Product meaning |
| --- | --- |
| Sound | A creative item with an immutable source asset and provenance; it can be referenced in several places. |
| Asset | One immutable audio file or derived media representation. |
| Annotation | User text attached to a sound, optionally a time range and explicit element label. |
| Favourite element | An annotation explicitly selected for reuse; it is not automatically an isolated stem. |
| Extraction | Estimated separation of a component from existing audio; leakage/artifacts are possible. |
| Recreation | Newly generated audio inspired by descriptions or references; it is not the original component. |
| Transformation | Processing existing audio, such as time stretching, pitch shifting, or engineering. |
| Layer | An independently controllable reference to audio in a synchronized session. |
| Version | Immutable snapshot of a layer session's membership, controls, sources, and timing. |
| Lineage | Parent/child relationships and the recipe used to make a creation. |
| Simulated | A demonstration using fixture or placeholder results, visibly distinguished from real processing. |

## Workflow requirements

### W1 — Creative vision and interpretations

The user enters a natural-language vision and chooses exactly **5, 10, or 20** interpretations. A generation batch retains the original text, count, project, and per-result generation metadata. Variations may use composed prompts and seeds where supported; do not claim every output will be musically distinct.

Validate empty input, count, and provider constraints before submission. Show queued/running/completed/failed counts and make completed results playable as they arrive. An additional batch must not replace earlier results. Retry only failed items when safe; partial failure retains successful results. Cancellation stops new submissions and explains if already submitted work may still finish or incur cost.

**Acceptance:** for each allowed count, a deterministic provider fixture produces that many independently identified results; invalid counts are rejected by the backend; partial failure/retry and reload preserve all prior successes. A separate live smoke test proves real generation before this capability is marked live.

### W2 — Discover

Discover displays generation results as waveform cards with playback, source/status labels, natural-language annotation entry, save-to-moodboard, and additional generation. Newly generated results append without discarding annotations, selections, or saved items. Results remain associated with their project even when not saved to the moodboard.

Proposed playback policy: one audition at a time in Discover and Moodboard; coordinated multi-part playback belongs to Music Layers. Saving the same sound twice is idempotent.

**Acceptance:** the user can play, pause, annotate, save, and generate more; saved state and annotations survive reload; failed and simulated results are unmistakable; starting a second audition stops the first.

### W3 — Persistent central moodboard

Show all saved sounds for the active project. Allow annotation creation/editing, adding/removing sounds, and keyboard-accessible multi-selection. Whole-sound annotations need no range; ranged annotations store valid start/end times. A user may explicitly label an element such as “bass groove” or “airy texture.” Text alone must not imply machine extraction.

Removing a sound from the moodboard removes its membership only. Existing descendants, assets, annotations, and saved layer versions remain accessible through project history. Editing an annotation does not retroactively change the recipe of a saved creation.

**Acceptance:** changes persist after browser reload and service restart; selection supports combining multiple sounds; removal and re-addition preserve identity and history; invalid ranges are rejected; switching projects never leaks another project's selection or board.

### W4 — Combine

The user selects at least two sounds and chooses **complete sounds** or **annotated favourite elements**. They can choose a reference sound and inspect/edit estimated tempo, key, and alignment information. Unknown musical characteristics remain unknown until corrected or reliably estimated.

Proposed adaptation control runs from Preserve to Freer adaptation (stored as 0–1), with a preview of intended changes. At 0, no automatic pitch/time transformation or generative rewrite occurs. Higher settings allow bounded transformations or recreation according to the selected method. The mapping is method-specific and recorded; it is not blindly equated with a provider strength field. Unsupported or excessive shifts produce an explanation and a choice, not an unannounced transformation.

For complete sounds, align and mix source audio, with explicitly chosen transformations. For favourite elements, require the user to confirm the annotation/range and whether the method is extraction or recreation. Unsupported extraction can be offered as recreation, but switching requires an explicit selection. Mixed methods record each parent's role.

**Acceptance:** both modes produce a preview with all input IDs, selected annotation snapshots, intended/applied changes, and operation labels; adaptation 0 preserves source pitch/time; changing adaptation changes the recorded recipe; unsupported extraction never silently generates a substitute. Real audio and listening checks establish that selected elements are meaningfully represented.

### W5 — Preview, save, and reuse lineage

Preview the new result alongside its parents before saving. Save creates a new sound ID, stores all parent sound IDs and the operation recipe, and adds the creation to the moodboard. Discarding a preview leaves its parents and board unchanged.

A saved child can become a parent in another creation. Users can inspect its source chain and reopen a recipe with the original annotation snapshots. Re-running a recipe creates another child; identical generation is not guaranteed even with the same seed.

**Acceptance:** A + B → C, followed by C + D → E, retains traversable links to A, B, C, and D; reload and export preserve the chain; edits to current annotations cannot rewrite C's history; failed saves never expose a child with missing provenance.

### W6 — Music Layers

Open sounds, extracted stems, and independently generated parts as synchronized layers. Each layer has an instrument/type icon, waveform, volume, mute, solo, and delete. A common transport provides play, pause, seek, and restart. Layers retain independent source references and alignment offsets.

Proposed control semantics:

- Volume changes only that layer's gain. Mute wins over solo; if any solo is active, only unmuted soloed layers are audible. Multiple solo selections are allowed.
- Delete removes a layer from the working session. Undo reverses the latest layer edit, including removal, control changes, or reset. A continuous slider gesture is one undo action.
- Reset restores the last explicitly saved version; before the first save it restores the session's initial snapshot. Reset is itself undoable.
- Save Version creates a new immutable snapshot. Loading an older version creates an editable working copy while keeping all prior versions intact.
- The working session and its undo history are persisted locally through the backend so a reload does not discard work. Transport position is a UI preference, not part of immutable creative history.

**Acceptance:** all layers start/seek against one audio clock; controls follow the rules above; delete/undo/reset/save/load work across reload; source checksums and prior snapshots remain unchanged. Test synchronization against the measurable targets in TASKS.md.

### W7 — Add Instrument

Accept any instrument name as free text, plus natural-language performance instructions, desired prominence, and a requested number of alternative takes. Do not restrict input to a fixed instrument catalog. Use existing music as a matching reference for tempo, key, rhythm, duration, and context where supported.

Prominence describes the requested musical role and the proposed initial gain; it does not guarantee that generation perfectly follows it. Present alternatives for audition. Adding a chosen take creates an independent layer and preserves the existing music and other alternatives. Further takes form a new job.

Any instrument may be requested, but generation quality and isolation must be verified. An unsupported or poor result needs a truthful status and retry/refine path. A full mixed generation cannot be presented as an independent instrument-only part unless an appropriate real separation step succeeds and is disclosed.

**Acceptance:** arbitrary instrument text reaches the saved recipe; multiple takes can be auditioned; the selected take has its own asset and gain/mute/solo controls; reference IDs and matching settings persist; muting the added layer leaves the original music intact. Listening checks cover familiar and unusual instrument requests.

### W8 — Voice & Melody

Record through the microphone or upload an audio file. Offer playback and validation before processing. Permission denial, missing microphone, interrupted capture, unsupported content, and excessive size/duration have recoverable states; upload remains available without recording permission.

The proposed directional semantics are:

- **Voice → Music:** use the vocal/hummed melody and timing as the reference; adapt or recreate music around it. Preserve the vocal source.
- **Music → Voice:** use music as the reference; adapt the supplied vocal's timing/pitch to it. Preserve the original voice and music. This does not mean cloning a voice or generating a singer's identity.

Optional audio engineering proposes explicit denoise, level, EQ, or dynamics steps on a derived copy, each with bypass and before/after audition. Record exactly which processing was applied. Advanced melody alignment is a feasibility gate; coarse tempo/key matching must not be advertised as note-accurate adaptation.

**Acceptance:** record and upload both create immutable assets; both adaptation directions have independently verified output and source/target lineage; bypass leaves the unengineered version available; transfer to Stable Audio is disclosed before a user initiates an operation requiring it. Unsupported precision is clearly stated and does not pass as a finished capability.

### W9 — Project and export

Collect the creative vision, saved references, selected sketches/versions, annotations, and lineage. Let the user choose references, sketches, available stems/independent layers, and a creative brief for export.

Proposed output is a ZIP containing chosen original reference files, WAV sketch renders, WAV stems/layers aligned to a shared start and duration, `manifest.json`, and `creative-brief.md`. The brief is deterministically assembled from the vision, selected annotations, instrument notes, and version settings; users can edit it. A new text model is not assumed.

The manifest maps included filenames to IDs, checksums, parent IDs, operation types, simulated status, alignment, rendering settings, and annotation snapshots. Include metadata for all lineage ancestors even when their audio is not selected, marking omitted audio explicitly. Distinguish extracted stems from independent generated parts. Disabled/unavailable stems must not export duplicates of a full mix under instrument names.

**Acceptance:** archive entries exist and decode; manifest references resolve to included assets or explicitly omitted ancestor metadata; stem durations/start points match; exported mix agrees with the chosen saved version; reloading the application before export produces the same selection and provenance. User filenames cannot escape the export directory.

## Cross-cutting acceptance

- Original file checksums remain unchanged through every workflow.
- State persists in SQLite and local media files; clearing browser local storage cannot destroy saved projects.
- Every visible result distinguishes real/simulated status independently from extracted/recreated/transformed/mixed origin.
- Jobs show honest stages and counts; do not invent progress percentages or completion times.
- Failures retain existing work and provide an actionable recovery path. No silent provider fallback or silent paid resubmission.
- No API secret is present in frontend bundles, browser storage, client network responses, logs, or exports.
- Basic creative tasks work by keyboard and at the agreed responsive viewport sizes. Exact visual approval occurs before building the screen baseline.
- Musical quality requires human listening evidence as well as automated assertions. Estimates and generated results can be imperfect; exact preservation is only claimed when verified.

## Decisions to resolve during authorized implementation

| Decision | Proposed default / required evidence |
| --- | --- |
| Final screen baseline | Obtain approved compositions/tokens consistent with the supplied direction before UI implementation. |
| Operating envelope | Start with desktop browser, one local user; measure a representative laptop before setting layer/duration limits. |
| Generation limits and cost | Read current provider contract, set batch/concurrency/spend limits, and show an estimate before generation. |
| Musical adaptation | Benchmark bounded pitch/time processing, favourite-element recreation, and both voice directions; agree tolerances after listening. |
| Instrument-only output | Verify generation/separation quality across representative instruments; do not imply arbitrary exact isolation. |
| Data retention | Retain source/history assets by default; explicit permanent project deletion and garbage collection are separate future decisions. |

Implementation dependencies, feasibility gates, and milestone tests are in [TASKS.md](TASKS.md). Component and persistence proposals are in [ARCHITECTURE.md](ARCHITECTURE.md).
