#!/usr/bin/env python3
"""JamJar: real Stable Audio 3 experiment. Default mode makes no network requests."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import uuid

import requests
from dotenv import load_dotenv

BASE = "https://api.stability.ai"
SUBMIT = BASE + "/v2beta/audio/stable-audio/text-to-audio"
RESULT = BASE + "/v2beta/audio/results/"
OUTPUTS = Path(__file__).resolve().parent / "outputs"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROMPTS = {
    "1": "Acoustic guitar-led instrumental music with soft piano and warm bass. "
         "Nostalgic and intimate, approximately 90 BPM, A minor. No vocals.",
    "2": "Dreamy electronic instrumental music with prominent drums, ambient synths "
         "and bass. Approximately 90 BPM, A minor. No vocals.",
}
ERRORS = {
    400: "Invalid request; inspect recorded provider error.",
    401: "Missing or invalid API key.",
    402: "Insufficient Stability credits.",
    403: "Provider rejected the request (including moderation).",
    404: "Generation not found or expired; do not automatically regenerate.",
    413: "Request too large.",
    422: "Provider could not process the content or parameters.",
    429: "Rate limited; bounded backoff exhausted.",
}
SAFE_HEADERS = {"content-type", "content-length", "x-request-id", "request-id",
                "finish-reason", "seed", "retry-after", "date"}


class ExperimentError(Exception):
    pass


def now():
    return datetime.now(timezone.utc).isoformat()


def scrub(value, key):
    """Never serialize a credential, including one unexpectedly echoed by the API."""
    if isinstance(value, dict):
        return {k: scrub(v, key) for k, v in value.items()
                if str(k).lower() not in {"authorization", "api_key", "stability_api_key"}}
    if isinstance(value, list):
        return [scrub(v, key) for v in value]
    if isinstance(value, str):
        if key:
            value = value.replace(key, "[REDACTED]")
        return re.sub(r"Bearer\s+\S+", "Bearer [REDACTED]", value, flags=re.I)
    return value


def parameters(sound, duration):
    return {"model": "stable-audio-3", "prompt": PROMPTS[sound],
            "duration": duration, "output_format": "wav", "steps": 8, "cfg_scale": 1}


def validate_key(key):
    """Reject obvious local configuration mistakes before a paid request."""
    return (key.startswith("sk-") and len(key) >= 20 and
            not any(char.isspace() for char in key) and
            not any(char in key for char in ("'", '"')) and
            not key.startswith("sk-sk-"))


def read_api_key():
    """Load the project-root .env over any inherited placeholder environment value."""
    load_dotenv(PROJECT_ROOT / ".env", override=True)
    return os.environ.get("STABILITY_API_KEY", "").strip()


class Experiment:
    def __init__(self, key, path, report, timeout=600, session=None):
        self.key, self.path, self.report = key, path, report
        self.timeout = timeout
        self.session = session or requests.Session()
        self.session.headers.update({"Authorization": "Bearer " + key,
                                     "Accept": "audio/*", "stability-client-id": "jamjar-experiment"})

    def save(self):
        # Only a small experiment report is replaced; audio is always written exclusively.
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(scrub(self.report, self.key), indent=2) + "\n")
        temp.replace(self.path)

    def event(self, sound, phase, response=None, error=None, elapsed=None):
        event = {"at": now(), "phase": phase, "elapsed_seconds": elapsed}
        if response is not None:
            event.update(status_code=response.status_code, headers={
                k.lower(): v for k, v in response.headers.items() if k.lower() in SAFE_HEADERS})
            if response.status_code != 200:
                try:
                    event["body"] = response.json()
                except ValueError:
                    event["body"] = response.text[:2000]
        if error:
            event["error"] = error
        self.report["sounds"][sound]["events"].append(event)
        self.save()

    @staticmethod
    def wait(seconds, deadline):
        remaining = deadline - time.monotonic()
        if seconds >= remaining:
            raise ExperimentError("Time budget exhausted; resume retrieval using the saved report.")
        time.sleep(seconds)

    @staticmethod
    def backoff(response, fallback):
        try:
            value = float(response.headers.get("Retry-After", fallback))
            return min(120, max(fallback, value))
        except ValueError:
            return fallback

    def submit(self, sound):
        item = self.report["sounds"][sound]
        item.update(status="submitting", started_at=now())
        self.save()
        deadline = time.monotonic() + 180
        for attempt in range(3):
            start = time.monotonic()
            try:
                # Multipart text fields; requests supplies the boundary automatically.
                response = self.session.post(SUBMIT, files={
                    k: (None, str(v)) for k, v in item["parameters"].items()
                }, timeout=(10, 60), allow_redirects=False)
            except requests.RequestException as exc:
                self.event(sound, "submit", error=type(exc).__name__, elapsed=time.monotonic()-start)
                raise ExperimentError("Submission outcome unknown; no automatic POST retry. "
                                      "Check provider history before approving another generation.") from None
            self.event(sound, "submit", response, elapsed=time.monotonic()-start)
            if response.status_code == 202:
                try:
                    generation_id = response.json()["id"]
                except (ValueError, KeyError, TypeError):
                    raise ExperimentError("Accepted request returned no usable ID; do not resubmit blindly.") from None
                if not isinstance(generation_id, str) or not re.fullmatch(r"[a-zA-Z0-9]{64}", generation_id):
                    raise ExperimentError("Unexpected generation ID; inspect report before proceeding.")
                item.update(generation_id=generation_id, accepted_at=now(), status="waiting")
                self.save()
                return
            if response.status_code == 429 and attempt < 2:
                self.wait(self.backoff(response, 60), deadline)
                continue
            message = ERRORS.get(response.status_code, "Unexpected submission response; outcome may be uncertain.")
            raise ExperimentError(f"HTTP {response.status_code}: {message} No automatic resubmission.")

    def poll(self, sound):
        item = self.report["sounds"][sound]
        generation_id = item.get("generation_id", "")
        if not re.fullmatch(r"[a-zA-Z0-9]{64}", generation_id):
            raise ExperimentError("No valid saved generation ID to retrieve.")
        wait_started = time.monotonic()
        deadline = wait_started + self.timeout
        failures = 0
        while time.monotonic() < deadline:
            start = time.monotonic()
            remaining = deadline - start
            try:
                response = self.session.get(RESULT + generation_id, timeout=(min(10, remaining), min(60, remaining)),
                                            allow_redirects=False, stream=True)
            except requests.RequestException as exc:
                self.event(sound, "poll", error=type(exc).__name__, elapsed=time.monotonic()-start)
                failures += 1
                if failures > 3:
                    raise ExperimentError("Retrieval failed after 3 retries; resume using saved ID.") from None
                self.wait(10 * failures, deadline)
                continue
            received_headers = time.monotonic()
            try:
                self.event(sound, "poll", response, elapsed=received_headers-start)
                if response.status_code == 200:
                    item["provider_wait_observed_seconds"] = round(received_headers-wait_started,3)
                    self.store_audio(sound, response)
                    item.update(status="succeeded", completed_at=now())
                    self.save()
                    return
            finally:
                response.close()
            if response.status_code == 202:
                self.wait(10, deadline)
                continue
            if response.status_code in {429, 500, 502, 503, 504}:
                failures += 1
                if failures <= 3:
                    self.wait(self.backoff(response, 60 if response.status_code == 429 else 10 * failures), deadline)
                    continue
            raise ExperimentError(f"HTTP {response.status_code}: " + ERRORS.get(
                response.status_code, "Result retrieval failed; inspect report and resume if appropriate."))
        raise ExperimentError("Polling deadline reached; resume retrieval without generating again.")

    def store_audio(self, sound, response):
        item = self.report["sounds"][sound]
        download_started = time.monotonic()
        data = response.content
        item["download_seconds"] = round(time.monotonic()-download_started,3)
        validation_started = time.monotonic()
        if response.headers.get("finish-reason", "SUCCESS").upper() != "SUCCESS":
            raise ExperimentError("Provider returned a non-success finish reason; see recorded metadata.")
        if not (len(data) > 44 and data[:4] in {b"RIFF", b"RF64"} and data[8:12] == b"WAVE"):
            raise ExperimentError("HTTP 200 did not contain a WAV; no audio success claimed.")
        target = Path(item.get("target_path", self.path.parent / f"sound_{sound}_{uuid.uuid4().hex[:8]}.wav"))
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as handle:
            handle.write(data)
        item.update(audio_file=target.name, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))
        self.save()  # Retain the original even if validation fails.
        try:
            probe = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams",
                                    "-of", "json", str(target)], capture_output=True, text=True, timeout=30, check=True)
            item["audio_metadata"] = json.loads(probe.stdout)
            subprocess.run(["ffmpeg", "-v", "error", "-i", str(target), "-f", "null", "-"],
                           capture_output=True, timeout=30, check=True)
        except (subprocess.SubprocessError, ValueError) as exc:
            raise ExperimentError(f"WAV retained but decode/probe validation failed ({type(exc).__name__}).") from None
        duration = float(item["audio_metadata"]["format"]["duration"])
        item["duration_matches_request"] = abs(duration - float(item["parameters"]["duration"])) <= 0.5
        if not item["duration_matches_request"] and not item.get("retain_duration_deviation"):
            raise ExperimentError("WAV decodes, but duration differs from request by more than 0.5 seconds.")
        item["wav_write_validation_seconds"] = round(time.monotonic()-validation_started,3)

    def run_sound(self, sound, resume=False):
        item = self.report["sounds"][sound]
        start = time.monotonic()
        try:
            if not resume:
                self.submit(sound)
            self.poll(sound)
        except (ExperimentError, OSError, KeyboardInterrupt) as exc:
            item.update(status="interrupted" if isinstance(exc, KeyboardInterrupt) else "failed",
                        error=type(exc).__name__ if isinstance(exc, OSError) else str(exc))
            raise ExperimentError(item["error"] or "Interrupted; inspect saved report before rerunning.") from None
        finally:
            item.setdefault("attempts", []).append({"at": now(), "resume_only": resume,
                                                    "elapsed_seconds": round(time.monotonic()-start, 3)})
            if "completed_at" in item:
                item["submission_to_completion_seconds"] = round((datetime.fromisoformat(item["completed_at"]) -
                    datetime.fromisoformat(item["started_at"])).total_seconds(), 3)
            self.save()


def generate_audio_file(prompt, duration, target_path, timeout=600):
    """Generate one custom prompt using the proven submission/polling path.

    This is the backend adapter used by the local JamJar prototype. It deliberately
    reuses the same auth preflight, Experiment submission, polling and ffmpeg
    validation as the standalone experiment. It returns only safe report metadata.
    """
    key = read_api_key()
    if not key:
        raise ExperimentError("STABILITY_API_KEY is missing")
    if not validate_key(key):
        raise ExperimentError("STABILITY_API_KEY has invalid local formatting")
    if not all(shutil.which(tool) for tool in ("ffprobe", "ffmpeg")):
        raise ExperimentError("ffprobe and ffmpeg are required for audio validation")
    target = Path(target_path).resolve()
    report_path = target.with_suffix(".report.json")
    params = {"model": "stable-audio-3", "prompt": str(prompt),
              "duration": duration, "output_format": "wav", "steps": 8, "cfg_scale": 1}
    report = {"experiment": "JamJar Stable Audio 3 generation", "created_at": now(),
              "simulated": False, "sounds": {"custom": {
                  "parameters": params, "target_path": str(target), "retain_duration_deviation": True,
                  "parent_sound_ids": [], "status": "not_submitted", "events": []}}}
    experiment = Experiment(key, report_path, report, timeout)
    try:
        experiment.run_sound("custom")
        return scrub(report["sounds"]["custom"], key)
    finally:
        experiment.session.close()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", help="request confirmation, then make paid submissions")
    parser.add_argument("--approve-charges", action="store_true", help="explicitly authorize the displayed credit cost")
    parser.add_argument("--sound", choices=["1", "2", "both"], default="both")
    parser.add_argument("--duration", type=int, choices=range(12, 16), default=15, metavar="12-15")
    parser.add_argument("--poll-timeout", type=int, default=600, metavar="SECONDS")
    parser.add_argument("--resume", type=Path, help="retrieve saved IDs only; never submits a new generation")
    parser.add_argument("--check-auth-config", action="store_true",
                        help="validate local key shape only; never contacts the provider")
    args = parser.parse_args()
    if not 30 <= args.poll_timeout <= 1800:
        parser.error("poll timeout must be between 30 and 1800 seconds")
    if args.resume and (args.execute or args.approve_charges):
        parser.error("resume is retrieval-only; omit execution/charge flags")
    if args.approve_charges and not args.execute:
        parser.error("--approve-charges requires --execute")
    if args.check_auth_config:
        key = read_api_key()
        if not key:
            print("AUTH CONFIG NOT READY: STABILITY_API_KEY is missing")
            return 1
        if not validate_key(key):
            print("AUTH CONFIG NOT READY: key format is invalid")
            return 1
        print(f"AUTH CONFIG READY: length={len(key)}, prefix_sk={key.startswith('sk-')}, "
              "whitespace_or_quotes=False")
        return 0
    sounds = ["1", "2"] if args.sound == "both" else [args.sound]
    if not args.resume:
        print(json.dumps({"mode": "paid execution requested" if args.execute else "preview: NO network calls",
                          "estimated_credits": 8 * len(sounds), "estimated_usd": 0.08 * len(sounds),
                          "requests": {s: parameters(s, args.duration) for s in sounds}}, indent=2))
        if not args.execute:
            return 0
    key = read_api_key()
    if not key:
        parser.error("STABILITY_API_KEY is missing; set it securely in your Terminal environment")
    if not validate_key(key):
        parser.error("STABILITY_API_KEY has invalid local formatting; expected an sk- key without whitespace or quotes")
    if not all(shutil.which(tool) for tool in ("ffprobe", "ffmpeg")):
        parser.error("ffprobe and ffmpeg must be installed for real audio validation")
    if not args.resume and not args.approve_charges:
        expected = f"GENERATE {len(sounds)}"
        try:
            answer = input(f"Charge approval: type {expected} to spend up to {8 * len(sounds)} credits: ")
        except EOFError:
            answer = ""
        if answer != expected:
            print("Cancelled; no API requests made.")
            return 1
    if args.resume:
        path = args.resume.resolve()
        report = json.loads(path.read_text())
        for sound in sounds:
            if sound not in report["sounds"]:
                parser.error(f"sound {sound} is absent from that report; use --sound")
            if report["sounds"][sound]["status"] == "succeeded":
                parser.error(f"sound {sound} already succeeded; no need to retrieve again")
    else:
        folder = OUTPUTS / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ_") + uuid.uuid4().hex[:8])
        folder.mkdir(parents=True, exist_ok=False)
        path = folder / "report.json"
        report = {"experiment": "JamJar Stable Audio 3 text generation", "created_at": now(), "simulated": False,
                  "python": sys.version.split()[0], "requests_version": requests.__version__,
                  "sounds": {s: {"parameters": parameters(s, args.duration), "parent_sound_ids": [],
                                 "status": "not_submitted", "events": []} for s in sounds}}
    experiment = Experiment(key, path, report, args.poll_timeout)
    experiment.save()
    print(f"Report: {path}", flush=True)
    try:
        for sound in sounds:
            print(f"Sound {sound}: {'retrieving existing ID' if args.resume else 'submitting'}", flush=True)
            experiment.run_sound(sound, resume=bool(args.resume))
            print(f"Sound {sound}: validated WAV saved ({report['sounds'][sound]['audio_file']})", flush=True)
    except ExperimentError as exc:
        print("Stopped: " + scrub(str(exc), key), file=sys.stderr)
        print(f"Inspect {path}. Use --resume REPORT --sound 1 or 2 if an ID was saved; do not blindly regenerate.", file=sys.stderr)
        return 1
    finally:
        experiment.session.close()
    print("Real WAVs saved and decode-validated. Listening/BPM/key assessment is still required.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
