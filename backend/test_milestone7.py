import unittest
from backend.compatibility import assess
class Compatibility(unittest.TestCase):
 def test_uncertainty_residual_and_half_time(self):
  parts=[dict(sound_id='a',name='guitar'),dict(sound_id='b',name='Background',residual=True)]
  estimates={'a':dict(bpm=70,beat=0,key=0,mode='major',key_confidence=.4),'b':dict(bpm=140,beat=None,key=2,mode='minor',key_confidence=.5)}
  report=assess(parts,estimates,dict(mode='balanced'))
  self.assertIn(1,report['layers'][1]['tempo_alternatives'])
  self.assertTrue(any('residual' in w for w in report['warnings']))
  self.assertTrue(any('uncertain' in w for w in report['warnings']))
  corrected=assess(parts,estimates,dict(mode='balanced',keys={'b':dict(tonic=0,mode='major')}))
  self.assertTrue(corrected['layers'][1]['corrected']['user_corrected'])
  self.assertEqual(estimates['b']['key'],2)
if __name__=='__main__':unittest.main()
