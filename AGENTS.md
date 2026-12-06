# JamJar — engineering instructions

Milestone 7 override: preserve pre-render compatibility review, manual key/mode correction, source-coherent alignment and complete version-4 recipes. Musical-quality acceptance is pending listening; do not claim an automatic matching improvement. No Voice/Add Instrument/Export authorization.

Milestone 6 override: combination correction controls, reliable previews and source-coherent transformations are implemented. Preserve source-group timing/gain, stale-preview protection and user selections. Do not claim downbeat/chord alignment or perfect separation from BPM/key estimates. See `docs/evidence/milestone6.md`; Voice/Add Instrument/Export remain outside scope.

Latest scope override: Milestone 5 Combine References is authorized and implemented. Review its evidence before further work; stop before Voice, Add Instrument and export. Preserve conservative alignment, immutable source files, reusable lineage and the continuing separation-quality/latency roadmap.

## Milestone 4.1 status (2026-12-05)

Automatic Music Layers is implemented. Opening Music Layers runs cached Demucs discovery, parses the original generation prompt and later annotation for missing-instrument candidates, and may perform at most two keyed SAM Base searches against the evolving residual. Prompt mentions are search evidence, never labels by themselves. Signal-only gates reject silent, duplicate-like, clipped, misaligned or poorly reconstructing targets; rejected candidates remain in Background / Other. See `docs/evidence/milestone41.md`.

Latest authorization: Milestone 4 Music Layers, Demucs/SAM integration, additive chips and bounded generation concurrency only. Stop after reviewable completion; do not begin cross-reference combination. Zero paid generation calls for this milestone; maximum one Demucs inference and one SAM Base inference, now used. Further verification must use cached outputs or mocks.

**Current brand and Milestone 3:** JamJar — "unseal your sound." Official logo: `frontend/public/brand/jamjar-logo.png`. Creative Brief → server-side Stable Audio generation → Sound Discovery → Moodboard is implemented; `/?demo=1` remains the fixture-only path.

## Current phase

Latest authorization overrides the historical experiment-only scope below: Milestones 1–3 are implemented (React/TypeScript/Vite/Tailwind, minimal FastAPI, browser-local Discovery → Moodboard state, and the server-only Stable Audio generation adapter). Stop for review before separation integration, combination or later features.

The user approved PRODUCT_SPEC.md and ARCHITECTURE.md on 2026-12-05. Stable Audio, Demucs and SAM feasibility experiments are complete. Current implementation authorization covers only the approved hackathon milestones; request explicit approval before chargeable API calls. Do not expand into production infrastructure without a milestone decision.

Read [PRODUCT_SPEC.md](PRODUCT_SPEC.md), [ARCHITECTURE.md](ARCHITECTURE.md), and [TASKS.md](TASKS.md) before further work. The app is named **JamJar** and uses the supplied logo at `frontend/public/brand/jamjar-logo.png`.

This is a weekend hackathon. Prioritize real end-to-end audio functionality. Advanced job recovery, concurrency protection, database revision management, and other non-essential infrastructure are deferred until core audio works. Requirements for those mechanisms below and in the architecture describe later hardening, not prerequisites for experiments. Preserve immutable audio, provenance, credential protection, truthful capability labels, and tests now.

## Product and design contract

- Build a creative exploration and music pre-production workspace, not a traditional DAW.
- Preserve all nine workflows in the product specification.
- Preserve the premium minimalist direction: charcoal navigation, plum, magenta, pink and coral accents, waveform cards, and instrument icons.
- Do not change the finalised product design without explicit user approval. If final design assets are supplied later, record their location and revision in PRODUCT_SPEC.md and use them as the visual baseline. No detailed mockups or pixel specifications have been supplied yet.
- Describe a necessary design change and its effect before seeking approval. Continue independent work that preserves the baseline.
- Do not silently narrow “any instrument,” omit a workflow, or replace an unavailable capability with an unrelated result.

## Required stack and boundaries

Use React, TypeScript, Vite, Tailwind CSS, FastAPI, SQLite, browser local storage, Stable Audio 3 API, Demucs, Librosa, FFmpeg, and Web Audio API in the roles proposed in ARCHITECTURE.md. Confirm compatible versions during the first authorized technical milestone; do not invent installed versions.

Keep provider integrations behind backend adapters. Keep durable project metadata in SQLite and audio in a backend-managed local filesystem store. Browser local storage is for preferences and recoverable UI drafts, not authoritative audio, lineage, credentials, or project persistence.

New runtime services, providers, or material stack substitutions require an explained proposal and user approval. Small development/test tooling choices may be made within the authorized milestone.

## Audio and provenance invariants

1. **Never overwrite original audio.** Imports and generation outputs become immutable assets. Separation, trimming, alignment, pitch/time changes, engineering, and rendering create new assets.
2. **Preserve lineage.** Every derived sound records parent sound IDs, input asset IDs, operation, settings, annotation snapshots, and tool/model versions where available. Publish audio metadata and lineage together. Reject cycles and missing parents.
3. **Preserve reusable history.** Save new creations and layer versions as new records. Removing a moodboard item or deleting a layer removes a reference from the working view; it does not erase source assets or historical versions.
4. **Distinguish operations.** Extraction estimates a component from existing audio. Recreation generates new audio inspired by a description/reference. Transformation changes an existing signal. Mixing combines signals. Never label recreation as extraction or claim perfect isolation.
5. **Be honest about capability.** Show simulated fixtures as “Simulated” in the interface, API metadata, saved versions, and exports. A descendant of simulated audio remains marked. Never silently fall back from a real operation to a simulation.
6. Musical estimates can be uncertain. Persist confidence/unknown states, allow correction, and do not imply exact melodic or timbral preservation without evidence.
7. Preview is reversible. Only an explicit save adds a new creation to the user's collection; preview assets may exist internally so jobs can recover safely.

## Security and reliability

- Stable Audio credentials stay in backend environment configuration. Never use a `VITE_` variable for a secret or expose credentials in frontend code, local storage, logs, URLs, exports, or commits.
- Future example environment files contain placeholders only. Exclude real environment files, audio stores, SQLite databases, temporary media, and model caches from version control when scaffolding is authorized.
- Validate uploads by decoded content as well as extension; enforce configured size/duration limits. Use server-generated paths and safe subprocess argument arrays, never interpolated shell commands.
- Default to a loopback-only, single-user local deployment. Public hosting needs a separate security design and authorization.
- For the current experiment, use a simple sequential script with bounded polling/retries and timeouts. Durable worker infrastructure is deferred. Never blindly resubmit an ambiguous paid provider request.
- Keep user recordings local unless an explicitly initiated operation requires provider upload; explain that transfer in the flow.
- Treat imported metadata and annotations as untrusted input. Render text safely and do not turn it into commands.

## Delivery discipline

- Implement only an authorized milestone and its necessary dependencies. Keep TASKS.md current using actual evidence.
- Test every milestone against its acceptance criteria. Use focused unit, integration, browser, audio-fixture, and listening checks as appropriate; passing UI tests alone does not establish musical quality.
- A mock-provider test proves application behavior, not Stable Audio or Demucs quality. Report live-provider validation separately.
- Check source checksums, lineage, reload persistence, and simulation labels whenever the milestone can affect them.
- Do not mark a milestone complete with failed criteria, a simulated substitute for a required real capability, or an unreported blocker. Seek an explicit scope decision if feasibility fails.
- Record commands/checks, outcomes, relevant screenshots/listening notes, limitations, and design approval references in the milestone evidence. Do not claim tests were run when they were only proposed.
- Keep README.md accurate: runnable instructions must describe existing code. Only experiment setup, preview, test, generation, and retrieval commands exist currently.
- Never log secrets or upload private media as part of testing without authorization. Use synthetic or appropriately licensed fixtures.

## Completion report

State what changed, how it was verified, remaining limitations, and whether any product/design decision needs approval. Do not deploy, publish, or expand scope just because a milestone passed.
