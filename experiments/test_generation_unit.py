"""Offline control-flow tests only. No provider calls or generated-music claims."""
import io
import json
from pathlib import Path
import tempfile
import unittest
import contextlib
from unittest.mock import Mock, patch
import wave

import requests

from test_generation import Experiment, ExperimentError, main, parameters, read_api_key, scrub, validate_key


def response(status, body=None, content=b"", headers=None):
    value = Mock(status_code=status, content=content, headers=headers or {}, text="error")
    value.json.return_value = body
    return value


class ExperimentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "report.json"
        self.session = Mock(headers={})
        self.report = {"sounds": {"1": {"parameters": parameters("1", 15), "events": []}}}
        self.exp = Experiment("private-unit-test-value", self.path, self.report, session=self.session)
        self.wait = patch.object(self.exp, "wait").start()
        self.addCleanup(patch.stopall)

    def test_submit_multipart_and_persist_id(self):
        self.session.post.return_value = response(202, {"id": "a" * 64})
        self.exp.submit("1")
        self.assertEqual(json.loads(self.path.read_text())["sounds"]["1"]["generation_id"], "a" * 64)
        options = self.session.post.call_args.kwargs
        self.assertEqual(options["files"]["duration"], (None, "15"))
        self.assertEqual(options["timeout"], (10, 60))
        self.assertFalse(options["allow_redirects"])

    def test_submit_timeout_is_never_retried(self):
        self.session.post.side_effect = requests.Timeout("private-unit-test-value")
        with self.assertRaisesRegex(ExperimentError, "outcome unknown"):
            self.exp.submit("1")
        self.assertEqual(self.session.post.call_count, 1)
        self.assertNotIn("private-unit-test-value", self.path.read_text())

    def test_server_error_never_resubmits(self):
        self.session.post.return_value = response(500, {"name": "internal_error"})
        with self.assertRaises(ExperimentError):
            self.exp.submit("1")
        self.assertEqual(self.session.post.call_count, 1)

    def test_rate_limit_retry_bounded(self):
        self.session.post.return_value = response(429, {"name": "rate_limit"})
        with self.assertRaises(ExperimentError):
            self.exp.submit("1")
        self.assertEqual(self.session.post.call_count, 3)
        self.assertEqual(self.wait.call_count, 2)

    def test_auth_credit_moderation_and_validation_stop(self):
        for status in (400, 401, 402, 403, 413, 422):
            with self.subTest(status=status):
                self.session.post.reset_mock()
                self.session.post.return_value = response(status, {"name": "error"})
                with self.assertRaisesRegex(ExperimentError, str(status)):
                    self.exp.submit("1")
                self.assertEqual(self.session.post.call_count, 1)

    def test_bad_id_rejected(self):
        self.session.post.return_value = response(202, {"id": "bad/../../id"})
        with self.assertRaises(ExperimentError):
            self.exp.submit("1")

    def test_poll_pending_then_ready_without_post(self):
        self.report["sounds"]["1"]["generation_id"] = "a" * 64
        self.session.get.side_effect = [response(202, {"status": "in-progress"}), response(200)]
        with patch.object(self.exp, "store_audio") as store:
            self.exp.poll("1")
        store.assert_called_once()
        self.session.post.assert_not_called()
        self.assertEqual(self.session.get.call_count, 2)

    def test_poll_retries_bounded(self):
        self.report["sounds"]["1"]["generation_id"] = "a" * 64
        self.session.get.side_effect = requests.ConnectionError("offline")
        with self.assertRaisesRegex(ExperimentError, "3 retries"):
            self.exp.poll("1")
        self.assertEqual(self.session.get.call_count, 4)

    def test_poll_expired_is_not_regenerated(self):
        self.report["sounds"]["1"]["generation_id"] = "a" * 64
        self.session.get.return_value = response(404, {"name": "generation_not_found"})
        with self.assertRaisesRegex(ExperimentError, "expired"):
            self.exp.poll("1")
        self.session.post.assert_not_called()

    def test_secret_redaction_and_header_allowlist(self):
        self.exp.event("1", "submit", response(401, {"errors": ["private-unit-test-value"],
            "authorization": "Bearer abc"}, headers={"Set-Cookie": "secret", "seed": "42"}))
        text = self.path.read_text()
        self.assertNotIn("private-unit-test-value", text)
        self.assertNotIn("Set-Cookie", text)
        self.assertIn('"seed": "42"', text)
        self.assertEqual(scrub("Bearer abc", ""), "Bearer [REDACTED]")

    def test_invalid_audio_is_not_saved_as_wav(self):
        with self.assertRaisesRegex(ExperimentError, "did not contain a WAV"):
            self.exp.store_audio("1", response(200, content=b"not audio"))
        self.assertEqual(list(Path(self.temp.name).glob("*.wav")), [])

    def test_local_silence_fixture_decode_and_immutable_writes(self):
        # A synthetic local unit-test fixture, never a provider result or project artifact.
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as handle:
            handle.setnchannels(2)
            handle.setsampwidth(2)
            handle.setframerate(44100)
            handle.writeframes(b"\0" * (15 * 44100 * 4))
        fixture = buffer.getvalue()
        self.exp.store_audio("1", response(200, content=fixture))
        first = self.report["sounds"]["1"]["audio_file"]
        self.exp.store_audio("1", response(200, content=fixture))
        self.assertNotEqual(first, self.report["sounds"]["1"]["audio_file"])
        self.assertEqual((Path(self.temp.name)/first).read_bytes(), fixture)
        self.assertTrue(self.report["sounds"]["1"]["duration_matches_request"])

    def test_wait_respects_deadline(self):
        with self.assertRaisesRegex(ExperimentError, "budget exhausted"):
            Experiment.wait(10, 0)

    def test_key_preflight_rejects_placeholder_shapes(self):
        self.assertFalse(validate_key("YOUR_API_KEY_PLACEHOLDER"))
        self.assertFalse(validate_key("sk-abc\n"))
        self.assertFalse(validate_key("sk-sk-" + "a" * 30))
        self.assertTrue(validate_key("sk-" + "a" * 48))

    def test_auth_config_check_is_local_only(self):
        with patch("sys.argv", ["test_generation.py", "--check-auth-config"]), \
                patch("test_generation.requests.Session") as session:
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main(), 0)
            self.assertIn("AUTH CONFIG READY: length=51, prefix_sk=True", output.getvalue())
            session.assert_not_called()

    def test_default_preview_creates_no_session(self):
        with patch("sys.argv", ["test_generation.py"]), patch("test_generation.requests.Session") as session:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(), 0)
            session.assert_not_called()

    def test_declined_charge_creates_no_session(self):
        with patch("sys.argv", ["test_generation.py", "--execute"]), patch("test_generation.requests.Session") as session:
            with patch.dict("os.environ", {"STABILITY_API_KEY": "sk-" + "a" * 48}):
                with patch("builtins.input", return_value="cancel"), contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(main(), 1)
            session.assert_not_called()


if __name__ == "__main__":
    unittest.main()
