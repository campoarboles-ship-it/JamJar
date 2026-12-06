import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.instruments import candidates, mentions


class AutomaticLayerRulesTests(unittest.TestCase):
    def test_prompt_candidates_skip_meaningful_demucs_stems_and_normalize(self):
        prompt = 'Late-night jazz with tenor saxophone, warm guitar, bass and ambient synths.'
        found = candidates(prompt, 'I love the trumpet and guitar.', ['guitar', 'bass'])
        self.assertEqual([x['instrument'] for x in found], ['trumpet', 'saxophone', 'synthesizer'])
        self.assertEqual(found[1]['prompt'], 'tenor saxophone')
        self.assertEqual(mentions('no drums, no bass, no piano, no vocals'), [])

    def test_quality_rejects_silent_target_and_accepts_finite_fixture(self):
        try:
            from backend.audio_quality import assess
        except ModuleNotFoundError as error:
            if error.name == 'numpy':
                self.skipTest('quality helper runs in the existing SAM/NumPy environment')
            raise
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            import wave
            def wav(path, value):
                with wave.open(str(path), 'wb') as f:
                    f.setnchannels(1); f.setsampwidth(2); f.setframerate(8000)
                    values = value if isinstance(value, list) else [value] * 8000
                    f.writeframes(b''.join(int(v * 20000).to_bytes(2, 'little', signed=True) for v in values))
            wav(root/'source.wav', [.2, .1] * 4000); wav(root/'target.wav', [.1, 0] * 4000); wav(root/'residual.wav', [.1, .1] * 4000)
            result = assess(root/'source.wav', root/'target.wav', root/'residual.wav')
            self.assertTrue(result['accepted'])
            self.assertAlmostEqual(result['reconstruction_error'],0)
            # A wrong target can pass a signal-only check if it is a real part of the mix.
            wav(root/'target.wav', [.1, .1] * 4000); wav(root/'residual.wav', [.1, 0] * 4000)
            self.assertIn('identity unverified',assess(root/'source.wav',root/'target.wav',root/'residual.wav')['reason'])
            wav(root/'target.wav', [.2, .1] * 4000); wav(root/'residual.wav', 0)
            self.assertEqual(assess(root/'source.wav',root/'target.wav',root/'residual.wav')['reason'],
                             'Target duplicates its input')
            wav(root/'target.wav', 0)
            self.assertFalse(assess(root/'source.wav', root/'target.wav', root/'residual.wav')['accepted'])


if __name__ == '__main__':
    unittest.main()
