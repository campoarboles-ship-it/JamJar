import unittest
from backend.combinations import resolve_target
from backend.compatibility import assess
from backend.app import _public_sound

class RecipeTests(unittest.TestCase):
    def test_duration_inheritance_and_explicit_override(self):
        rows={'a':{'lineage':{'render':{'duration_target':12}}},
              'b':{'lineage':{'render':{'duration_target':18}}},'legacy':{}}
        self.assertEqual(resolve_target(None,['a','b'],'b',rows.__getitem__),18)
        self.assertEqual(resolve_target(None,['a','legacy'],'legacy',rows.__getitem__),12)
        self.assertEqual(resolve_target(20,['a','b'],'b',rows.__getitem__),20)
        self.assertEqual(resolve_target(None,['legacy'],None,rows.__getitem__),15)
        self.assertEqual(resolve_target(None,['legacy'],None,rows.__getitem__,12),12)

    def test_close_tempo_warning_points_to_user_controls(self):
        parts=[dict(sound_id='a',name='drums'),dict(sound_id='b',name='Background',residual=True)]
        estimates={id:dict(bpm=120,beat=.05,key=0,mode='major',key_confidence=.6) for id in ('a','b')}
        report=assess(parts,estimates,dict(mode='balanced'))
        self.assertIn('Desync',report['phrase_compatibility'])
        self.assertTrue(any('mute it to compare' in warning for warning in report['warnings']))

    def test_fixture_and_generation_provenance(self):
        from backend.app import _row
        self.assertEqual(_public_sound(_row('acoustic'))['origin'],'fixture')
        self.assertEqual(_public_sound(_row('generated_f26ab518ef63'))['origin'],'generated')

if __name__=='__main__':unittest.main()
