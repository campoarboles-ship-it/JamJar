# JamJar — proposed architecture

Milestone 9 combination recipes record a resolved duration target separately from actual render duration. An explicit target takes precedence over inherited saved-mix targets and the workspace default. Version 6 repeats use neighboring audio for a 25 ms crossfade on the original region period.

Milestone 7: deterministic compatibility reports reuse local analysis before rendering; version-4 cache keys include key corrections and preserve-pitch. Reports and complete requested/applied recipes accompany saved lineage. No provider, queue or model additions.

Milestone 6 uses version-3 combination cache keys including correction settings. Whole-source analysis and shared source gain protect relationships among ingredients. FFmpeg overlap-add handles bounded tempo changes; uncertainty/mode checks gate pitch changes. UI drafts and layer controls use browser-local preferences; immutable audio/recipes stay backend-managed. See `docs/evidence/milestone6.md` for limitations.

Milestone 5 override: local Combine endpoints resolve cached layer IDs, run an isolated Librosa/SoundFile subprocess, cache preview WAVs and transformation metadata under `data/combinations`, and register a new reference only on Save. Aligned ingredients become cached Music Layers so recursive combinations need no immediate model rerun. See `docs/evidence/milestone5.md` for analysis heuristics and limitations.

## Milestone 4.1 implementation override

Music Layers now performs incremental automatic discovery. A keyed filesystem `analysis.json` records the immutable source hash, Demucs composition, prompt/annotation candidates, attempts, timings and quality decisions. Standard Demucs stems appear first; `other` is named `Background / Other`. Up to two explicit non-standard candidates are searched with SAM Base, preferably from the current background residual. Rejected outputs remain auditions/history only. The synchronized Web Audio transport and manual extraction remain available; durable jobs and revision management remain deferred.

Milestone 4 implementation override: one local FastAPI process uses a shared two-thread pool for Stable Audio, serialized subprocesses in existing Demucs/SAM environments for separation, checksum/prompt keyed filesystem manifests for caching, and a single Web Audio context for synchronized layers. This supersedes historical implementation-status notes below; the full architecture remains future scope. No durable queues or database were added.

**Current brand and Milestone 1 refinement:** JamJar — "unseal your sound." Official unchanged logo: `frontend/public/brand/jamjar-logo.png`, supplied as Refined Jamjar Sound Logo.png. This supersedes historical logo-deferral and naming notes below. Approved palette: plum, magenta, pink and coral over charcoal. Creative Brief is the initial screen with editable prompt and 5/10/20 ideas or 2-reference dev/demo selection. Explore sounds passes prompt/count in React memory to existing demo discovery; it does not generate audio. No persistence; stop before Milestone 2.

**Status:** architecture approved on 2026-12-05; application components below are not implemented. Only the Stable Audio experiment is currently authorized.  
**Date:** 2026-12-05. Product behavior is defined in [PRODUCT_SPEC.md](PRODUCT_SPEC.md).

## Hackathon delivery override

Milestone 1 now implements only a read-only FastAPI fixture catalog/audio endpoint and React discovery interface. Vite proxies API requests locally; one HTML audio element handles audition playback. Shared Web Audio scheduling remains a future layers feature. No database or workers yet. User has selected SAM Base default and Small configurable fallback for a later milestone; neither is integrated now.

Prioritize working end-to-end core audio. Use a sequential Python experiment now. Defer durable queue/lease recovery, concurrency protection, optimistic revisions, crash reconciliation infrastructure, backup automation, and other non-essential hardening until core audio works. The detailed architecture below remains the approved direction; these mechanisms are later work, not gates to feasibility. Immutable audio, lineage metadata, credential protection, bounded retries/timeouts, and truthful results remain required. No frontend, database, FastAPI server, or worker service is authorized in the current task. The app is JamJar; logo work is deferred.

## System shape

Use a modular monolith with a React client, FastAPI API, and a separate Python worker on the same local machine. SQLite stores project state and durable job records; a local filesystem stores immutable audio. This keeps the requested stack small while isolating slow audio work from the interactive API.

```mermaid
flowchart LR
    UI[React + TypeScript + Vite + Tailwind] --> API[FastAPI]
    UI --> Player[Web Audio engine]
    UI --> Prefs[localStorage: preferences and drafts]
    API --> DB[(SQLite: projects, lineage, jobs)]
    API --> Files[(Local immutable audio store)]
    Worker[Python job worker] --> DB
    Worker --> Files
    Worker --> Provider[Stable Audio 3 API]
    Worker --> DSP[Demucs / Librosa / FFmpeg]
    API --> Media[Validated media streaming]
    Media --> Player
```

FastAPI's documentation distinguishes small background tasks from heavy computation. The proposed durable worker is an application design choice; do not rely on request-process background tasks for recoverable audio jobs. [FastAPI background-task guidance](https://fastapi.tiangolo.com/tutorial/background-tasks/)

## Component responsibilities

| Component | Responsibility | Boundary |
| --- | --- | --- |
| React/TypeScript | Screens, annotations, multi-selection, job state, version controls | Does not call Stable Audio or directly write durable media. |
| Vite/Tailwind | Build tooling and approved visual tokens/components | No provider secret in build-time public variables. |
| Web Audio engine | Audition, shared transport, gain/mute/solo, buffer lifecycle | Playback controls do not modify source files. |
| FastAPI | Validation, project commands, versioning, job submission/status, media/export delivery | No long-running DSP in request handlers. |
| SQLite | Durable domain records, jobs, lineage, migrations | Source of truth for metadata; no media blobs required. |
| Local filesystem | Originals, generated originals, derived assets, waveform peaks, export archives | Immutable audio paths; temporary writes are isolated. |
| Stable Audio adapter | Text/audio-conditioned generation and provider polling where supported | Credentials and vendor-specific payloads stay server-side. |
| Demucs adapter | Supported stem separation | No promise of arbitrary-instrument extraction. |
| Librosa analysis | Beat/tempo, spectral/pitch features and analysis helpers | Estimates have uncertainty; melody understanding is not guaranteed. |
| FFmpeg adapter | Validation/probing, conversion, render/mix, supported processing | Argument arrays, constrained paths, time/resource limits. |

Librosa provides audio/music analysis primitives; the product's matching decisions and confidence rules still need implementation and validation. [Librosa documentation](https://librosa.org/doc/latest/index.html)

## Proposed repository layout

The root planning documents and `experiments/` exist now. The following is a future organization, not a scaffolding request:

```text
frontend/src/
  app/                 navigation and project context
  features/            discover, moodboard, combine, layers, instruments, voice, project
  components/          approved shared controls, waveform cards, instrument icons
  audio/               transport, scheduling, buffers, gain graph
  api/                 typed client generated from the backend contract
backend/app/
  api/                 request/response models and route handlers
  domain/              sounds, annotations, lineage, sessions, versions
  services/            project commands and orchestration
  providers/           Stable Audio adapter and explicit simulated adapter
  audio/               Demucs, Librosa, FFmpeg adapters and recipes
  jobs/                durable queue, worker, recovery, cancellation
  persistence/         SQLite repositories and migrations
backend/tests/         domain, API, recovery, and audio-fixture tests
frontend/tests/        UI, audio scheduling, accessibility tests
tests/e2e/             end-to-end workflows and export verification
docs/evidence/         milestone results and approved design references
data/                  ignored local database, assets, temporary files, exports
```

Keep audio operations independently testable. Route handlers should delegate to domain services rather than contain provider calls and file mutations. The first technical milestone chooses compatible dependency versions and locks them.

## Persistence and domain model

Use generated stable IDs, UTC timestamps, explicit schema versions, foreign keys, and optimistic revision checks for mutable records. Enable SQLite foreign-key enforcement for every connection. Proposed WAL mode, busy timeouts, short write transactions, and a single initial worker limit local contention; SQLite is not a proposed multi-host queue.

| Entity | Key fields and relationships |
| --- | --- |
| Project | ID, title, creative vision, timestamps, revision. |
| AudioAsset | ID, project ID, server path, checksum, byte size, codec, sample rate, channels, duration, role, availability. Immutable after publication. |
| Sound | ID, project ID, primary asset ID, origin operation ID (nullable for imports), title, real/simulated provenance, creation timestamp. |
| Operation | ID, type, method, original/composed prompt, parameter snapshot, tool/model versions, provider request ID/seed when supplied, status, timestamps. Immutable recipe once submitted. |
| OperationInput | Operation ID, sound ID, asset ID, role, annotation snapshot/range, requested/applied adaptation. Supports multiple inputs and intermediate assets. |
| SoundParent | Child sound ID, parent sound ID, operation ID, relationship/role. Defines the reusable sound DAG. |
| Analysis | Asset ID, analyzer/version, BPM/key/beat estimates, confidence or unknown, user override, analysis timestamp. Recipes snapshot effective values. |
| Annotation | ID, sound ID, text, optional range/element label, favourite flag, revision/timestamps. Mutable current text; operation snapshots remain fixed. |
| MoodboardItem | Project ID, sound ID, position, saved timestamp; unique pair. Removing membership does not delete Sound. |
| GenerationBatch | ID, project ID, requested count, prompt snapshot, aggregate status; has per-item jobs. |
| Job | ID, project ID, operation ID, batch/item ID, state, attempt metadata, provider ID, lease, cancellation flag, error, idempotency key. |
| LayerSession | ID, project ID, initial snapshot, working revision, last saved version ID. |
| SessionLayer | ID, session ID, source sound/asset IDs, gain, mute, solo, offset, trim, instrument label, processing references. Current editable state. |
| SessionEdit | Session ID, ordered revision, reversible before/after change; persists undo history. |
| LayerVersion | ID, session ID, parent version ID, immutable layer/control/timing snapshot, recipe schema version. |
| Export | ID, project ID, selected version/reference IDs, immutable manifest snapshot, output asset/path, job status. |

Sound is the user-facing provenance node; assets track exact files. A source can have several derivatives. Multi-parent relationships are first-class, not a single `parent_id` field. Enforce same-project input references in the initial scope. A new derived sound is inserted with all parents in one transaction; cycle checks and restricted deletion protect the graph. Asset relationships also record intermediate extraction, padding, alignment, and engineering steps even when these are not separate moodboard cards.

### Immutable storage and publication

1. Ingest or process into a job-specific temporary directory using generated filenames.
2. Probe/decode, validate resource limits, compute checksum, and verify expected media properties.
3. Move to a new unique immutable asset path on the same filesystem; never replace an existing asset path.
4. Commit asset, operation outputs, sound parents, and visible result records in a short SQLite transaction.
5. A crash between file placement and database commit can leave an orphan file, not a visible broken sound. Recovery quarantines/reconciles orphans; no automatic deletion of sources/history.

Reference deletion uses restricted foreign keys. Board removal and layer deletion change membership only. Preview discard hides temporary results; retention cleanup is a separate policy. Backups include a consistent SQLite snapshot and all referenced files, then validate checksums during restore. Missing files produce a repairable availability error instead of recreating or rewriting an original.

### Browser storage

Versioned localStorage keys may hold active project ID, display preferences, panel state, transport preference, and unsaved prompt drafts. Keep credentials, audio bytes, authoritative annotations, layer history, and lineage out. Handle unavailable/full/corrupt localStorage gracefully; the backend remains authoritative. Use expected revisions to detect conflicting tabs rather than silently overwriting newer edits.

## API proposal

Version routes under `/api/v1`. Use typed validation and structured errors with a stable code, safe message, and retryability. Creation of long work returns HTTP 202 with a local job ID; polling returns stored state and completed output IDs. Optimistic mutable writes carry `expected_revision`; stale updates return a conflict.

| Route family | Proposed operations |
| --- | --- |
| `/projects` | Create/list/read/update projects and vision. |
| `/projects/{id}/generations` | Submit a 5/10/20 interpretation batch; list previous batches/results. |
| `/projects/{id}/sounds` | List project sounds, including discoveries and historical sources. |
| `/projects/{id}/imports` | Upload/recording ingest job. |
| `/sounds/{id}/annotations` | Create/read/edit annotations with range validation. |
| `/projects/{id}/moodboard` | Read board; add/remove membership; persist ordering. |
| `/sounds/{id}/lineage` | Read ancestor/descendant metadata and reusable recipe. |
| `/projects/{id}/combinations` | Submit selected inputs, favourite snapshots, method and adaptation. |
| `/previews/{id}/save` | Idempotently promote a preview to a saved creation/board membership. |
| `/projects/{id}/sessions` | Create/read layer session and initial snapshot. |
| `/sessions/{id}/edits` | Apply add/delete/gain/mute/solo/alignment commands with revisions. |
| `/sessions/{id}/undo`, `/sessions/{id}/reset` | Reversible commands on working state. |
| `/sessions/{id}/versions` | Save/list/load immutable snapshots into working state. |
| `/sessions/{id}/instrument-takes` | Submit instrument request, prominence, references, alternative count. |
| `/projects/{id}/voice-adaptations` | Submit direction, voice/music sources, matching and engineering options. |
| `/jobs/{id}` | Read progress; request cancellation or explicit safe retry. |
| `/assets/{id}/audio`, `/assets/{id}/waveform` | Validated file delivery, range support, waveform data. |
| `/projects/{id}/exports` | Submit export from an immutable selection/version snapshot; download ready archive. |
| `/capabilities` | Report available/experimental/unavailable/simulated operations and current limits. |

Idempotency keys are scoped by project and action with a payload fingerprint. A key reused with a different request is rejected. Local idempotency prevents duplicate jobs and saves; it cannot guarantee exactly-once billing from a provider that offers no matching guarantee.

## Durable jobs and provider integration

Proposed states: `queued → running → succeeded | failed | cancelled`; provider uncertainty uses `needs_reconciliation`. Stages such as submitting, waiting, downloading, analyzing, rendering, and saving accompany state. Batch aggregate states also allow `partially_succeeded`. Show stage/count progress, not fabricated percentages.

The worker claims a job transactionally with a lease and heartbeat, then releases the DB transaction before processing. On restart, expired leases are inspected. Local transforms can resume/retry using immutable inputs. If a provider request ID exists, resume polling that ID. If submission may have succeeded but no ID was stored, flag reconciliation and do not submit again automatically. This explicitly handles the crash window between provider acceptance and local persistence.

Respect provider backoff/limits and configurable global concurrency. Stop queued work on cancellation. For already submitted requests, cancellation is best effort; retain returned results internally and explain any charge uncertainty. Never add a late cancelled result to the moodboard automatically. Treat authentication, insufficient credit, moderation, invalid content, rate limits, timeouts, expiry, and download failures distinctly. Retryable downloads/polls have bounded retries; paid submissions require a safe retry policy.

Stable Audio documents asynchronous generation and polling. The proposed adapter persists provider IDs promptly and downloads successful results to local immutable storage. It keeps the API key server-side and records safe model/request metadata. Exact limits, fields, cost, and account access must be revalidated during M1 rather than frozen into UI assumptions. [Stability API reference](https://docs.stability.ai/api-reference)

## Audio pipelines and capability gates

| Pipeline | Proposed mechanism | Feasibility / truthfulness gate |
| --- | --- | --- |
| Interpretations | Stable Audio requests with prompt variants and seed metadata where available | Verify real account/model access and outputs; no fabricated batch parameter. |
| Complete-sound combine | Analyze → user-confirm reference → align/transform derivatives → mix → preview | At adaptation 0 preserve pitch/time; do not promise automatic musical compatibility. |
| Favourite extraction | Selected range/component → supported Demucs separation → alignment/mix | Element text is not a separator; unsupported types need another explicitly chosen method. |
| Favourite recreation | Annotation/reference prompt composition → supported generation → preview | Newly generated material may only approximate a selected idea. |
| Add Instrument | Generate takes using reference context → validate instrument-only output → align independent layer | Reject/disclose unwanted accompaniment; arbitrary input does not guarantee isolated output. |
| Voice → Music | Analyze voice melody/timing → condition or transform music within verified capability | Pitch tracking for a monophonic hum is not a general arrangement engine. |
| Music → Voice | Analyze music reference → transform voice timing/pitch, bounded by verified method | Note-level mapping and vocal quality need a real feasibility result. |
| Engineering | Explicit configured FFmpeg/DSP steps → new derivative with bypass | No “mastered” or “cleaned” label without actual processing. |
| Export | Freeze selection → render mix/stems → assemble brief/manifest → validate archive | Source assets remain unchanged; all lineage/simulation metadata carries through. |

Demucs documents drums, bass, vocals and other separation, with an additional six-source model adding piano and guitar. It does not establish arbitrary-instrument isolation. Pin and test a compatible model/runtime and retain separation settings and artifacts in provenance. [Demucs repository](https://github.com/facebookresearch/demucs)

Stable Audio's integration guide describes text-to-audio, audio-to-audio, and inpainting operations. These interfaces alone do not prove faithful favourite-element reuse, isolated arbitrary instruments, or bidirectional note-accurate melody matching. Those are product-specific experiments, not assumed provider features. [Stable Audio integration guide](https://stability.ai/explainers/ai-audio-generation-api-how-to-add-to-product)

A capability registry records real/experimental/unavailable support separately from simulation mode. Demo fixtures may exercise interaction flows while a capability is unavailable, but labels must persist in saved children and exports. Simulated output cannot satisfy a live milestone's acceptance gate.

### Musical matching and adaptation recipe

Store reference source, estimated/user-confirmed BPM and key, analysis confidence, beat/phrase offsets, permitted shifts, adaptation amount, method, and actual applied changes. Ambiguous estimates allow a manual override or no adaptation. Test known-tempo/key fixtures and non-tonal material. Alignment onsets, tempo, harmony, timbre, and arrangement are distinct aspects; matching one does not prove all.

For signal processing, map adaptation to documented bounds on time/pitch changes and alignment choices. For recreation, map it to prompt/reference controls supported by that operation. At zero, route through a preservation path rather than generating new content. If generation is necessary for the selected method, require a nonzero setting with a clear explanation. Store input resampling, padding, trimming, and original timeline mappings as derivatives; do not silently alter what the user uploaded.

### Playback and layer rendering

Use one AudioContext with a shared scheduled start time and per-layer source/gain nodes. Decode/resample playback buffers to the context rate and retain original files separately. Schedule offsets against the audio clock, not JavaScript interval ticks or separate HTML audio element clocks. Create new source nodes after pause/seek and rebuild their offsets from the shared transport position. Scheduling is based on Web Audio's timed `start` API. [AudioBufferSourceNode scheduling](https://developer.mozilla.org/en-US/docs/Web/API/AudioBufferSourceNode/start)

The audio engine lives outside React render cycles. Use short gain ramps to prevent control clicks. Handle suspended contexts, device changes, decode failures, and visibility changes explicitly. Bound decoded-buffer memory and expose loading; establish a supported layer/duration envelope during profiling. Shorter layers play silence after their end unless a loop is explicitly selected; do not stretch/loop them silently.

Working layer state uses a reversible command history; saved versions use immutable snapshots. Offline exports resolve the same offsets, trims, gains, mute/solo rules, and processing references. Define canonical render sample rate/channel layout during M1 and use it for all exported stems and mixes. Apply any clipping prevention as an explicit recorded render step, retaining the unprocessed source.

## Security, privacy, and operational limits

- Bind the initial backend to loopback. Use a development proxy or explicit allowed origins and reject unexpected origins/hosts for state-changing local requests. Do not expose the local file service to the network by default.
- Load `STABILITY_API_KEY` only in the backend/worker environment. Redact credentials, signed URLs, and sensitive request bodies from logs. Return only safe error details.
- Accept bounded uploads, probe actual content, reject path traversal, and never execute uploaded filenames. Run FFmpeg/Demucs with safe argument arrays, timeouts, constrained resource use, and isolated temp directories.
- Resolve media IDs to server-owned paths. Do not accept arbitrary filesystem paths or remote fetch URLs from clients.
- Keep recordings local except for operations the user initiates with disclosed external processing. Avoid audio/prompt payloads in operational logs.
- Add maximum upload size/duration, decoded-memory budget, batch/take limits, queue capacity, and provider spending controls. M1 determines values from provider contracts and hardware evidence.
- Log job IDs, stages, timings, safe failure codes, asset IDs and tool versions. Support disk-full recovery and a backup/restore procedure before release.
- Public deployment, authentication/authorization, encryption/storage service choices, and multi-user isolation require a later architecture review.

## Validation strategy

Use synthetic impulses, tones, known-tempo loops, and appropriately licensed stems to verify alignment, controls, transformations, and export semantics. Use mocked provider responses for deterministic retries/failures and a separately reported live smoke test for actual generation. Check waveform output against the audio, inspect final screens against the approved design, and document listening results for creative quality.

All tests and milestone exit criteria are specified in [TASKS.md](TASKS.md). Current experiment validation and blockers are recorded in TASKS.md and experiments/README.md; application-level tests remain future work.
