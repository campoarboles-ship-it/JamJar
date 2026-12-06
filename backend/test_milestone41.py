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

    def test_weak_target_left_in_background_fails_for_any_instrument(self):
        import importlib.util
        if not importlib.util.find_spec('numpy'):
            self.skipTest('quality helper runs in the existing audio environment')
        from backend.audio_quality import assess
        import math
        import struct
        import wave

        def write(path, values):
            with wave.open(str(path),'wb') as wav:
                wav.setparams((1,2,8000,0,'NONE','not compressed'))
                wav.writeframes(b''.join(struct.pack('<h',round(sample*32767)) for sample in values))

        with tempfile.TemporaryDirectory() as temp:
            source,target,residual=(Path(temp)/name for name in ('source.wav','target.wav','residual.wav'))
            background=[.17*math.sin(2*math.pi*389*i/8000) for i in range(8000)]
            for requested, frequency in (('saxophone',211),('flute',529),('guitar',97)):
                with self.subTest(instrument=requested):
                    truth=[.15*math.sin(2*math.pi*frequency*i/8000) for i in range(8000)]
                    mixed=[a+b for a,b in zip(truth,background)]
                    write(source,mixed)
                    write(target,[.075*x for x in truth])
                    write(residual,[.97*x for x in mixed])
                    failed=assess(source,target,residual)
                    self.assertFalse(failed['accepted'])
                    self.assertEqual(failed['failure_code'],'empty_target')
                    self.assertGreater(failed['target_ratio'],.032)
                    self.assertGreater(failed['residual_source_correlation'],.999)
                    write(target,truth)
                    write(residual,background)
                    good=assess(source,target,residual)
                    self.assertTrue(good['accepted'])
                    self.assertLess(good['target_residual_correlation'],.001)
                    self.assertLess(good['reconstruction_error'],.001)


if __name__ == '__main__':
    unittest.main()
