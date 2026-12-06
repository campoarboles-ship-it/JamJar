# Resona — Stable Audio 3 integration experiment

Status on 2026-12-05: environment and script prepared; offline checks passed. **No paid submissions or actual generated WAVs yet.** Charge approval is pending. The logo is deferred. No frontend, database, FastAPI service, or production job system is included.

## Verified official API contract

Checked 2026-12-05 against the official documentation, not the legacy Stable Audio 2 endpoints:

| Item | Verified contract / experiment choice |
| --- | --- |
| Submission | `POST https://api.stability.ai/v2beta/audio/stable-audio/text-to-audio`, multipart form. |
| Required field | `prompt`, at most 10,000 characters. |
| Model | `stable-audio-3`. |
| Duration | 1–380 seconds; this experiment requests 15 seconds explicitly. |
| Output | `mp3` or `wav`; explicitly request `wav`. |
| Optional controls | `seed`: 0–4294967294 (0/omitted is random); `steps`: 4–8 (default 8); `cfg_scale`: 1–25 (default 1). |
| Musical direction | BPM and key are prompt text, not dedicated structured controls. Fidelity requires listening/analysis. |

Source: [official text-to-audio reference](https://docs.stability.ai/api-reference/stable-audio/text-to-audio). The experiment leaves seed random and explicitly sends steps 8 / cfg_scale 1.

Authenticate both requests with `Authorization: Bearer …`, read only from `STABILITY_API_KEY`. Submission returns HTTP 202 and a generation ID. Poll `GET https://api.stability.ai/v2beta/audio/results/{id}`: 202 means pending, 200 returns audio with `Accept: audio/*`. Result headers can include seed and finish reason; they are recorded only when actually returned. The reference illustrates `audio/mpeg` for retrieval; the script requests WAV at submission and checks the returned WAV signature and full decoding rather than trusting that example MIME type. [Official retrieval reference](https://docs.stability.ai/api-reference/audio-results/fetch-audio-result)

The general reference says results are retained for 24 hours and require the same API key for retrieval. It documents 150 requests per 10 seconds and a 60-second block after exceeding the limit. This experiment runs sequentially, normally polling every 10 seconds. [General API reference](https://docs.stability.ai/api-reference)

The listed rate is **8 credits per successful generation**, with 1 credit = US$0.01: **two outputs = 16 credits / US$0.16**, independent of the short clip length. The text-to-audio reference says failed generations are not charged. An uncertain client timeout does not establish provider failure; the script does not automatically repeat that submission. [Official pricing](https://docs.stability.ai/pricing)

## Environment and installation

Observed: Apple Silicon arm64, macOS 15.7.3 (24G419), Python 3.14.2, FFmpeg/FFprobe 9.1. The `.venv` is already created and isolated from system packages. Its installed dependencies are locked in `requirements-lock.txt`; `requests` handles HTTP and `python-dotenv` loads the project-root `.env`. No Stability SDK, FastAPI, ML model, or audio-processing Python package is needed for this HTTP experiment.

If recreating this setup in **Mac Terminal using zsh**, run:

```zsh
cd "/Users/santiagocampo/Documents/ChatGPT/Music Tech Hackathon"
python3 -m venv .venv
.venv/bin/python -m pip install -r experiments/requirements-lock.txt
```

Python 3.14 is suitable for this HTTP experiment. Compatibility with Demucs/Librosa and their ML dependencies is untested; do not assume this environment is the future audio-processing environment.

The script loads `.env` from the project root with override enabled, so it takes precedence over an inherited placeholder `STABILITY_API_KEY`. Run this local-only check before any paid execution:

```zsh
.venv/bin/python experiments/test_generation.py --check-auth-config
```

Expected output reports only the key length, `sk-` prefix status, and whitespace/quote status. It never prints the key and never contacts Stability.

The initial sandboxed package download failed DNS/network access; a dependency-only network escalation succeeded. No Stability API call was involved. Normal Mac Terminal may not share this app's network restriction.

## Preview and offline checks — no charges

```zsh
cd "/Users/santiagocampo/Documents/ChatGPT/Music Tech Hackathon"
.venv/bin/python experiments/test_generation.py
.venv/bin/python -m unittest discover -s experiments -p 'test_generation_unit.py' -v
.venv/bin/python -m pip check
```

Default mode prints the two request payloads and cost, then exits without contacting the API or creating output files. Tests use mocked HTTP responses and a temporary synthetic silence WAV for local FFmpeg validation; they do not prove real music generation and do not leave a pretend result in the output directory.

## Secure key entry

The key was present in the agent's environment. A new Terminal may have a different environment. If it is not already exported there, enter it without echo or shell-history exposure:

```zsh
read -rs 'STABILITY_API_KEY?Paste Stability API key (hidden): '
printf '\n'
export STABILITY_API_KEY
```

Do not paste the key into chat, a command argument, a source file, or a committed environment file. There is no need to print it to verify it. The script reports only a missing-key error if absent. HTTP debug logging is not enabled; only allowlisted response headers and redacted response bodies are saved.

## Execute after charge approval

These commands are the live experiment; they are intentionally **not executed yet**:

```zsh
cd "/Users/santiagocampo/Documents/ChatGPT/Music Tech Hackathon"
.venv/bin/python experiments/test_generation.py --execute
```

The script displays both prepared prompts (guitar/piano/bass and electronic/drums/synths/bass), each at 15 seconds, approximately 90 BPM and A minor. It then asks you to type `GENERATE 2` to approve up to 16 credits. Nothing is submitted if you cancel. `--approve-charges` exists for agent execution only after explicit chat approval or for a user who deliberately chooses non-interactive approval.

Results go to a unique directory under `experiments/outputs/`:

```text
<UTC timestamp>_<unique ID>/
  report.json
  sound_1_<unique ID>.wav
  sound_2_<unique ID>.wav
```

The console prints the exact report path. The report records request parameters, actual IDs and allowlisted response metadata, each HTTP status/error, per-request elapsed times, submission-to-completion wall time, retrieval attempts, WAV checksum/size, FFprobe metadata, and decoded duration. Generation wall time includes polling/download delay; it is not an invented provider compute-time measurement. Audio files are written exclusively with unique names; original bytes are never re-encoded or overwritten. Reports and audio are gitignored to keep local artifacts separate from code.

After success, open the directory printed by the script in Finder, or use this command with the actual directory name:

```zsh
open "experiments/outputs/PASTE_ACTUAL_RUN_DIRECTORY_HERE"
```

Listen to both WAVs with Quick Look or QuickTime. Assess instrument presence, style, artifacts, tempo and key; successful decoding alone does not confirm those creative requests. Do not begin the next experiment until both real audio files are playable and results are recorded in TASKS.md.

## Errors, limits, and retrieval without another paid generation

Connect/read timeouts are 10/60 seconds. Result polling defaults to a 600-second budget per sound, adjustable to 30–1800 seconds via `--poll-timeout`. Transient retrieval failures allow three retries with backoff, and pending polls are bounded by the overall budget. Explicit submission HTTP 429 rejection allows at most two retries with at least 60 seconds backoff. Timeout, connection failure, HTTP 5xx, redirects, or unexpected submission responses stop without a repeated POST. Authentication, credits, moderation, invalid parameters, expired IDs, and malformed audio have distinct failures. Ctrl-C retains the report and stops the second request.

If a report contains a generation ID but retrieval failed/timed out, use the printed actual report path:

```zsh
.venv/bin/python experiments/test_generation.py --resume "experiments/outputs/PASTE_ACTUAL_RUN_DIRECTORY_HERE/report.json" --sound 1
```

Use `--sound 2` for the second existing ID. This mode makes GET retrieval requests only; it never resubmits. Already-successful items are refused. If sound 1 failed, sound 2 may still be `not_submitted`; resume cannot generate it. After resolving sound 1, a separately approved `--execute --sound 2` run costs up to 8 credits. Do not rerun the full paid command blindly after any failure; if no ID was received, inspect the provider account/history first.

## Recorded validation and remaining blockers

- All 15 offline tests passed; the commands and outcomes are recorded in TASKS.md.
- No-network request preview passed; `pip check` reported no broken requirements.
- FFprobe/full FFmpeg decoding and non-overwriting file writes passed using only a temporary synthetic unit-test fixture.
- Live auth/account credits, real response metadata/timings, actual generated files, and listening quality remain unverified pending charge approval. No actual provider error has occurred because no provider request has been made.
