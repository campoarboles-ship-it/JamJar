"""Exercise actual DSP on controlled harmonies, without any AI models."""
import tempfile,unittest,json
from pathlib import Path
import numpy as np
import soundfile as sf
from backend.combine_runner import run, repeat_region, repeat_on_period

class AlignmentTest(unittest.TestCase):
    def test_repeat_keeps_period_and_joins_on_adjacent_samples(self):
        region=np.linspace(.1,.7,400)[:,None]
        tail=np.linspace(.701,.75,25)[:,None]
        output,count=repeat_on_period(region,1500,25,continuation=tail)
        self.assertEqual((len(output),count),(1500,3))
        for join in (400,800,1200):
            self.assertAlmostEqual(float(output[join,0]-output[join-1,0]),.001,places=6)
            np.testing.assert_array_equal(output[join+25:join+100],region[25:100])
    def test_crossfade_and_fifteen_seconds_with_detached_layer(self):
        probe=np.linspace(-.5,.5,300)[:,None]
        joined,repeats=repeat_region(probe,580,20)
        self.assertEqual((len(joined),repeats),(580,1))
        self.assertLess(np.max(np.abs(np.diff(joined[:,0]))),.06)
        with tempfile.TemporaryDirectory() as directory:
            folder=Path(directory);rate=44100;parts=[]
            for i,seconds in enumerate((5,6)):
                path=folder/f'input{i}.wav'
                sf.write(path,.12*np.sin(2*np.pi*220*np.arange(rate*seconds)/rate),rate)
                parts.append(dict(path=str(path),source_path=str(path),sound_id=str(i),name='piano',delay_seconds=.35 if i else 0))
            originals=[Path(p['path']).read_bytes() for p in parts]
            run(dict(components=parts,parents=['0','1'],mode='close',recipe={'region_seconds':4,'extend_loop':True}),folder)
            info=json.loads((folder/'result.json').read_text())
            self.assertEqual(info['duration'],15)
            self.assertEqual(info['duration_target'],15)
            self.assertEqual(info['excerpt_type'],'repeated_desync')
            self.assertEqual(info['components'][0]['loop_period_seconds'],4)
            self.assertEqual([p['loop_count'] for p in info['components']],[3,3])
            self.assertAlmostEqual(info['components'][0]['crossfade_seconds'],.025,places=4)
            delayed,_=sf.read(folder/'part_1.wav')
            self.assertFalse(np.any(delayed[:round(.35*rate)]))
            self.assertEqual(originals,[Path(p['path']).read_bytes() for p in parts])
            self.assertLess(info['peak'],1)
            custom=folder/'custom';custom.mkdir()
            run(dict(components=parts,parents=['0','1'],mode='close',
                     recipe={'target_duration_seconds':12,'region_seconds':4,'extend_loop':True}),custom)
            explicit=json.loads((custom/'result.json').read_text())
            self.assertEqual((explicit['duration_target'],explicit['duration']),(12,12))

            single=folder/'single';single.mkdir()
            run(dict(components=parts,parents=['0','1'],mode='close',
                     recipe={'target_duration_seconds':15,'region_seconds':5,'extend_loop':True}),single)
            fallback=json.loads((single/'result.json').read_text())
            self.assertLessEqual(fallback['duration'],5)
            self.assertEqual(fallback['components'][0]['loop_count'],0)
            self.assertTrue(any('does not fit' in warning or 'one pass' in warning for warning in fallback['warnings']))
            boundary=folder/'boundary';boundary.mkdir()
            run(dict(components=parts,parents=['0','1'],mode='close',
                     recipe={'target_duration_seconds':15,'region_seconds':fallback['duration'],
                             'extend_loop':True}),boundary)
            result=json.loads((boundary/'result.json').read_text())
            self.assertTrue(any('no room for a 25 ms crossfade' in warning for warning in result['warnings']))
    def test_pitch_and_render(self):
        with tempfile.TemporaryDirectory() as directory:
            folder=Path(directory); parts=[]; sr=22050; t=np.arange(sr*5)/sr
            for i,root in enumerate([261.63,293.66]):
                x=sum(np.sin(2*np.pi*root*r*t)*.08 for r in [1,2**(4/12),2**(7/12)])
                path=folder/f'source{i}.wav'; sf.write(path,x,sr)
                parts.append(dict(path=str(path),source_path=str(path),sound_id=str(i),name='piano'))
            run(dict(components=parts,parents=['0','1'],mode='balanced'),folder)
            result=json.loads((folder/'result.json').read_text())
            self.assertEqual(result['components'][1]['semitones'],-2)
            audio,rate=sf.read(folder/'mix.wav');self.assertEqual(rate,44100)
            self.assertEqual(audio.shape[1],2);self.assertLessEqual(np.max(abs(audio)),.951)

if __name__=='__main__': unittest.main()
