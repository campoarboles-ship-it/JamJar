import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec('scipy'),'Run with the existing audio environment')
class VoiceFitAudioTest(unittest.TestCase):
    def test_only_subtract_close_voice_waveform(self):
        import numpy as np
        from backend.review_audio import RATE, fit_candidate, rms
        from experiments.voice_fit import project_voice

        rng=np.random.default_rng(7349)
        voice=rng.normal(0,.14,(3*RATE,2)).astype('float32')
        piano=np.repeat((.025*np.sin(np.arange(len(voice))*2*np.pi*233/RATE))[:,None],2,axis=1)
        target=fit_candidate(voice,len(voice),.04)*.8+piano
        candidate,report=project_voice(voice,target)
        self.assertIsNotNone(candidate)
        self.assertAlmostEqual(report['lag_seconds'],.04,places=5)
        self.assertLess(rms(candidate-piano),.0001)
        self.assertIsNone(project_voice(voice,piano)[0])
        self.assertIsNone(project_voice(voice,voice)[0])
