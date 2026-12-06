"""Deterministic audio checks for source guidance and immutable candidate assembly."""
import tempfile
from pathlib import Path
import unittest
import numpy as np
import soundfile as sf
from backend.instrument_audio import guidance,assemble
from backend.review_audio import RATE,read,audition,fit_candidate

class InstrumentAudioTest(unittest.TestCase):
    def test_voice_guidance_keeps_pauses_without_inventing_key_or_bpm(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'voice.wav'
            t=np.arange(8*RATE)/RATE
            signal=.2*np.sin(2*np.pi*220*t)
            signal[(t<.4)|((t>2)&(t<4))|(t>7.5)]=0
            sf.write(path,signal,RATE)
            result=guidance(str(path),True)
            self.assertIsNone(result['tempo']);self.assertIsNone(result['key'])
            self.assertEqual(len(result['phrases']),2)
            self.assertAlmostEqual(result['onset_seconds'],.4,delta=.02)
            self.assertAlmostEqual(result['last_activity_seconds'],7.5,delta=.04)

    def test_render_is_shared_timeline_sum_and_candidate_is_immutable(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);t=np.arange(3*RATE)/RATE
            for name,hz in [('source',211),('part',317)]:
                sf.write(root/(name+'.wav'),np.repeat((.1*np.sin(2*np.pi*hz*t))[:,None],2,axis=1),RATE,subtype='FLOAT')
            target=root/'candidate.wav'
            assemble([str(root/'part.wav')],str(target));before=target.read_bytes()
            assemble([str(root/'part.wav')],str(target));self.assertEqual(target.read_bytes(),before)
            with self.assertRaises(ValueError):assemble([str(root/'source.wav')],str(target))
            audition(dict(source=str(root/'source.wav'),candidate=str(target),render=str(root/'mix.wav'),
                          offset=.139,source_level=.65,candidate_level=.4))
            expected=read(str(root/'source.wav'))*.65+fit_candidate(read(str(target)),len(t),.139)*.4
            self.assertTrue(np.array_equal(read(str(root/'mix.wav')),expected))

    def test_excess_tail_crops_without_padding_a_short_result(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);signal=np.ones((RATE*11,2),dtype=np.float32)*.1
            sf.write(root/'long.wav',signal,RATE,subtype='FLOAT')
            report=assemble([str(root/'long.wav')],str(root/'cropped.wav'),10.48)
            self.assertEqual(report['duration'],10.48)
            self.assertEqual(report['trimmed_seconds'],.52)
            report=assemble([str(root/'cropped.wav')],str(root/'short.wav'),11)
            self.assertEqual(report['duration'],10.48)
            self.assertEqual(report['trimmed_seconds'],0)
