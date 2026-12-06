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
from backend.test_add_instrument_conditioned import candidate_fixture


class AddInstrumentRescueTest(unittest.TestCase):
    def test_conditioned_short_candidate_cannot_be_saved_even_as_partial(self):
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
                 patch.object(add,'isolate',side_effect=candidate_fixture),patch('backend.layers.STORE',root/'layers'):
                client=TestClient(api.app)
                id=str(uuid.uuid4())
                path='/api/add-instrument/'+id
                create=client.post('/api/add-instrument',json=dict(id=id,source_id='jazz',instruments=['piano'],
                                  approve_upload_and_cost=True))
                self.assertEqual(create.status_code,202,create.text)
                add.POOL.submit(lambda:None).result(timeout=15)
                self.assertEqual(generate.call_count,1)
                ready=client.get(path).json()
                self.assertEqual(ready['provider_mode'],'audio-to-audio')
                self.assertFalse(ready['source_audio_uploaded'])
                self.assertTrue(ready['candidate_check']['fit']['partial'])
                self.assertEqual(client.get(path+'/alignment').status_code,409)
                self.assertEqual(client.post(path+'/render-audition',json={'offset':0,'source_level':1,'candidate_level':1}).status_code,409)
                normal=client.post(path+'/accept',json={'confirmed':True,'offset':.1})
                self.assertEqual(normal.status_code,409)
                self.assertFalse((root/'layers'/'jazz').exists() and list((root/'layers'/'jazz').iterdir()))
                partial=client.post(path+'/accept',json={'confirmed':True,'offset':.1,'allow_partial':True})
                self.assertEqual(partial.status_code,409)
                self.assertEqual(add.digest(source),checksum)
