"""Test the partial accompaniment gate with a short, independent audio fixture."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import uuid

from fastapi.testclient import TestClient

import backend.add_instrument as add
import backend.app as api
from backend.test_layer_workflow import tone


class AddInstrumentRescueTest(unittest.TestCase):
    def test_normal_provider_request_sends_phrase_guidance_only(self):
        with tempfile.TemporaryDirectory() as directory:
            folder=Path(directory)
            source=folder/'voice.wav'
            source.write_bytes(tone(8))
            job=dict(source_id='voice',source_sha256=add.digest(source),voice_source=True,
                     settings={'prompt':'Play piano.'})
            timing=dict(onset_seconds=.38,last_activity_seconds=7.8,phrases=[[.38,2.1],[5.2,7.8]])
            with patch.object(add,'read_api_key',return_value='test-key'),patch.object(add,'validate_key',return_value=True), \
                 patch.object(add,'measure',return_value=timing) as measure,patch.object(add,'AudioPilot') as pilot:
                def finish(sound):
                    report=pilot.call_args.args[2]
                    report['sounds'][sound].update(sha256='test',audio_metadata={'format':{'duration':'8'}},
                                                   attempts=[{'elapsed_seconds':.1}])
                pilot.return_value.run_sound.side_effect=finish
                add.transform(source,folder,job)
                measure.assert_called_once_with({'guidance':str(source)})
                self.assertIsNone(pilot.call_args.kwargs['source'])
                self.assertFalse(pilot.call_args.args[2]['source_audio_uploaded'])
                self.assertIn('closing phrase between 5.2 and 7.8 seconds',job['settings']['prompt'])

    def test_short_candidate_requires_explicit_partial_save(self):
        source=api.sound_path('jazz')
        checksum=add.digest(source)
        with tempfile.TemporaryDirectory(dir=api.DATA_DIR) as directory:
            root=Path(directory)

            def fake_provider(source_path,folder,job):
                self.assertEqual(source_path,source)
                preview=folder/'preview.wav'
                preview.write_bytes(tone(4,317))
                return dict(audio_sha256=add.digest(preview),duration=4)

            with patch.object(add,'STORE',root/'jobs'),patch.object(add,'transform',side_effect=fake_provider) as generate, \
                 patch('backend.layers.STORE',root/'layers'):
                client=TestClient(api.app)
                id=str(uuid.uuid4())
                path='/api/add-instrument/'+id
                create=client.post('/api/add-instrument',json=dict(id=id,source_id='jazz',instruments=['piano'],
                                  approve_upload_and_cost=True))
                self.assertEqual(create.status_code,202,create.text)
                add.POOL.submit(lambda:None).result(timeout=15)
                self.assertEqual(generate.call_count,1)
                ready=client.get(path).json()
                self.assertEqual(ready['provider_mode'],'text-to-audio')
                self.assertFalse(ready['source_audio_uploaded'])
                self.assertTrue(ready['candidate_check']['fit']['partial'])
                alignment=client.get(path+'/alignment').json()
                self.assertGreater(alignment['fit']['uncovered_ending_seconds'],9)
                normal=client.post(path+'/accept',json={'confirmed':True,'offset':.1})
                self.assertEqual(normal.status_code,409)
                self.assertFalse((root/'layers'/'jazz').exists() and list((root/'layers'/'jazz').iterdir()))
                partial=client.post(path+'/accept',json={'confirmed':True,'offset':.1,'allow_partial':True})
                self.assertEqual(partial.status_code,200,partial.text)
                layer=next(layer for layer in partial.json()['layers'] if layer.get('manual_review'))
                self.assertEqual(layer['name'],'Piano · partial')
                self.assertEqual(layer['manual_review']['offset'],.1)
                self.assertTrue(layer['manual_review']['fit']['partial'])
                self.assertEqual(add.digest(source),checksum)
