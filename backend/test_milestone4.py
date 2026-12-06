import json, tempfile, time, threading, unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import backend.app as api
from experiments.test_generation import ExperimentError

class GenerationTests(unittest.TestCase):
 def test_batches_concurrency_partial(self):
  active=peak=0
  lock=threading.Lock()
  def fake(prompt,duration,target):
   nonlocal active,peak
   with lock: active+=1;peak=max(peak,active)
   time.sleep(.03)
   with lock: active-=1
   return {}
  with patch.object(api,'generate_audio_file',side_effect=fake),patch.object(api,'_save_generated'),patch.object(api,'GENERATED',[]),patch.object(api,'_public_sound',side_effect=lambda x:x):
   client=TestClient(api.app)
   for count in (2,5,10,20):
    result=client.post('/api/generate',json={'prompt':'test','count':count}).json()
    self.assertEqual(len(result['references']),count)
    self.assertEqual(len({r['id'] for r in result['references']}),count)
   self.assertEqual(peak,2)
   with patch.object(api,'generate_audio_file',side_effect=[{},ExperimentError('failure')]):
    result=client.post('/api/generate',json={'prompt':'test','count':2}).json()
    self.assertEqual(len(result['references']),1);self.assertEqual(len(result['errors']),1)

if __name__=='__main__': unittest.main()
