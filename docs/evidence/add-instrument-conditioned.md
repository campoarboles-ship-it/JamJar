# Add Instrument — exact-source conditioning

2026-12-06. This change is limited to Add Instrument, its provider adapter, and focused regressions. Existing SAM inference, separation quality gates, styling, export, and Combine code are unchanged. The separate batch-coordination edits present in the workspace are excluded from this commit.

## Normal application path

The Add Instrument button posts `mode=source_conditioned`. The backend resolves the selected original asset, verifies its hash, measures it locally, and sends its exact bytes with the instrument/role prompt to `/v2beta/audio/stable-audio/audio-to-audio`. For a voice import this is `lineage.original_asset`, not the decoded playback WAV. Both upload and playback hashes are retained. The saved voice example is actually an MP3; WAV and MP3 multipart filenames/MIME types are handled explicitly. Unsupported originals are rejected before billing, without silent conversion.

The receipt preserves source ID/path/hash, request mode, duration, prompt, strength, generation ID, provider status and safe response metadata. The job can recover its accepted provider ID from the receipt after interruption. Ambiguous submissions are never automatically resubmitted. Credentials remain server-side and are scrubbed from provider reports.

Guidance includes measured active start/end and approximate phrase spans. Short voices use conservative voiced-pitch tracking, with unknown melody when confidence is insufficient and no inferred BPM/key. Music receives only stable estimated pulse or sufficiently distinct tentative tonal estimates. These estimates never establish musical matching.

Strength is 0.35. Provider duration is rounded up to a whole second because the earlier fractional 10.48-second request returned 10 seconds. Excess extracted audio is cropped into a new candidate on the original timeline; short audio is never padded to appear complete. The transformed full mix remains unchanged.

## Extraction and acceptance

One cached-or-new Demucs pass examines the transformed output. Requested common instruments use their dedicated stems. Other requests use at most one existing SAM Base search on that pass's untouched Demucs Other, with the unchanged SAM quality gates. Source layer state and source files are never modified during this check. No original-mix SAM search is introduced.

The provider mix is always labelled a transformed full mix. It has switch-only comparison playback and cannot be overlaid, rendered over the source or accepted as an instrument. A viable extracted candidate gets the existing shared timeline. Level/similarity, active timing, source duration and known-source-layer checks reject empty, duplicate-like, badly truncated or severely late candidates. New conditioned requests cannot bypass duration rejection with the historical partial-layer option. Signal checks do not prove instrument identity or absence of altered source content. Publication requires explicit human confirmation of requested instrument, bleed, attacks/phrases/ending and transport synchronization; accepted layers use the existing shared catalog consumed by Music Layers and Combine.

## Cached real audio evidence

Local listening page: `data/add-instrument-conditioned-review/listen.html`. Detailed hashes, guidance, model manifests, rejected candidates and comparison reports are retained under that directory and `data/separated/instrument_*`. No private audio is committed.

| Earlier paid request | Actual cached result | Decision |
| --- | --- | --- |
| Saved voice note plus piano | Source 10.48 s, active 0.38–10.40 s. Transformed mix 10.00 s. Demucs piano's sustained activity only 9.78–9.98 s; first attack 9.40 s late. | Rejected. Only a transformed mix and inadequate extraction are retained. |
| Existing 15 s jazz soundtrack plus piano | Piano stem classified effectively silent relative to the transformed mix by the existing separator. | Rejected. No independent piano published. |

These requests predate this change. The earlier voice upload was the decoded WAV, not the original MP3. They are cached comparison evidence, not proof of a fresh request through the updated button path. Two local Demucs passes were needed because no matching transformed-output stem cache existed; subsequent reads reused those outputs. No SAM inference, downloads or new paid requests were made.

**Outcome 2 for cached provider material:** source audio had been sent, but no usable separate matched instrument was obtained. Add Instrument remains incomplete pending a successful real result and human listening. A human listening assessment has not been supplied for this comparison; no timbre/bleed/melody success is claimed.

## Verification

- Frontend production build passed.
- `JAMJAR_COORDINATED_BATCH=0 backend/.venv/bin/python -m unittest backend.test_add_instrument_conditioned backend.test_add_instrument_rescue backend.test_layer_workflow backend.test_repair` — 16 passed. The flag isolates an unrelated in-progress batch-coordination change. Includes exact original MP3/WAV bytes through the normal route into multipart submission, receipt/hash lineage, one-shot ambiguous-failure handling, blocked transformed mixes and partial candidates, and existing layer/voice regressions.
- `backend/.combine-venv/bin/python -m unittest backend.test_instrument_audio backend.test_voice_fit_audio` — 4 passed. Phrase gaps, unknown voice BPM/key, immutable assembly, crop-without-padding, exact rendered sample sum and conservative voice subtraction.
- Isolated browser backend uses `JAMJAR_DATA_DIR=.../data/add-instrument-conditioned-review/browser backend/.venv/bin/python -m uvicorn backend.conditioned_test_server:app --host 127.0.0.1 --port 8012`. All provider HTTP and extraction are explicitly mocked there; it never reads a real key or submits provider traffic.
- Browser command: `JAMJAR_CONDITIONED_TEST_URL=http://127.0.0.1:8012 npx playwright test tests/add-instrument-conditioned.spec.ts tests/milestone10.spec.ts --grep 'normal button|transformed full mix stays|Add Instrument saves' --workers=1`. Covers the real UI-to-backend-to-mocked-provider path, shared-clock scheduling, Unmask without rescheduling, seek, playable render, transformed-only rejection, request recovery and discard.

## Pending one-call proposal

`data/add-instrument-conditioned-review/proposed-one-call.json` contains the exact local original voice asset, hashes, complete source-derived prompt, and proposed piano role. Maximum one new provider call, 11-second output for the 10.48-second source, strength 0.35. Expected local follow-up is one Demucs run and zero SAM runs for piano. Estimated wall time is roughly 30–120 seconds including guidance, provider wait and local extraction, not a guaranteed SLA.

The official [audio-to-audio reference](https://docs.stability.ai/api-reference/stable-audio/audio-to-audio) lists 8 credits per successful request, and [pricing](https://docs.stability.ai/pricing) defines one credit as $0.01, checked 2026-12-06. The cap is therefore 8 credits / $0.08. Fresh submission requires the user's explicitly requested approval checkpoint. Musical success will still require human listening before publication.

## Approved normal-path live test

The user approved exactly one fresh call after reviewing the source and cost. Chrome used the normal Add Instrument button with the saved 10.48-second voice note. The backend uploaded its exact 240,598-byte original MP3 (SHA-256 prefix `716314da`), with the reviewed piano prompt, strength 0.35 and 11-second duration. The final settings equal the pre-approved proposal. The provider accepted one submission and returned a valid 11-second WAV. The full provider ID and job ID are retained in the local receipt and `data/add-instrument-conditioned-review/live/result.json`. The original hash remains unchanged.

**Final outcome 2: source audio was sent, but only a transformed mix was obtained.** The new local Demucs pass found negligible piano. No independent candidate was accepted and nothing was published to Music Layers or Combine. No retry, second paid call or SAM invocation occurred. One successful call has a listed cost of 8 credits ($0.08). Live source, transformed result and rejected piano estimate are playable from the local listening page. Human listening is still pending; the signal failure is sufficient to reject this as a matched independent instrument. Add Instrument is not marked complete.
