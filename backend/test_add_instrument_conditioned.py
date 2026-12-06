"""Normal API -> multipart provider regression, with no network or model calls."""
import json
from pathlib import Path
import tempfile
import subprocess
import unittest
from unittest.mock import Mock, patch
import uuid

from fastapi.testclient import TestClient
import requests
from backend import add_instrument as add, app as api
from backend.test_layer_workflow import tone
from experiments.add_instrument_pilot import AudioPilot, ENDPOINT


def candidate_fixture(source, folder, job, service):
    """Explicit synthetic extracted fixture for transport/publication tests only."""
    candidate = folder/'candidate.wav'
    candidate.write_bytes((folder/'preview.wav').read_bytes())
    check = add.measure(dict(source=str(source),candidate=str(candidate),siblings={},independent=True))
    return dict(status='comparison_only' if check.get('block') or (check.get('fit') or {}).get('partial') else 'needs_listening',
                candidate_sha256=add.digest(candidate),check=check,detail='Synthetic test isolation')


class ConditionedInstrumentTest(unittest.TestCase):
    def test_api_uploads_exact_voice_and_music_bytes_and_preserves_request_id(self):
        for voice in (False, True):
            with self.subTest(voice=voice),tempfile.TemporaryDirectory(dir=api.DATA_DIR) as temp:
                root=Path(temp); source=root/'source.wav'; source.write_bytes(tone(8,197))
                original=source
                if voice:
                    original=root/'original.mp3'
                    subprocess.run(['ffmpeg','-v','error','-i',str(source),str(original)],check=True)
                item=dict(id='conditioned-fixture',title='Test voice' if voice else 'Test music',
                    path=str(source.relative_to(api.ROOT)),lineage={'operation':'recording' if voice else 'generation',
                             **({'original_asset':str(original.relative_to(api.ROOT)),'source_sha256':add.digest(original)} if voice else {})})
                timing=dict(duration=8,onset_seconds=.38,last_activity_seconds=7.8,phrases=[[.38,2.1],[5.2,7.8]])
                calls=[]
                def post(session,endpoint,files,**options):
                    calls.append(endpoint)
                    self.assertEqual(endpoint,ENDPOINT)
                    self.assertEqual(files['audio'][1].read(),original.read_bytes())
                    self.assertEqual(files['audio'][2],'audio/mpeg' if voice else 'audio/wav')
                    self.assertEqual(files['strength'],(None,'0.6'))
                    self.assertEqual(files['duration'],(None,'8'))
                    self.assertIn('5.20–7.80s',files['prompt'][1])
                    self.assertIn('soft replies',files['prompt'][1])
                    self.assertIn('complete mix containing both the original audio and the new instrument',files['prompt'][1])
                    self.assertIn('Add the requested instrument as an audible part',files['prompt'][1])
                    self.assertNotIn('Record only',files['prompt'][1])
                    self.assertNotIn('Do not reproduce the source',files['prompt'][1])
                    self.assertNotIn('BPM',files['prompt'][1])
                    return Mock(status_code=202,headers={},json=lambda:{'id':'b'*64})
                def poll(experiment,sound):
                    result=experiment.report['sounds'][sound]
                    path=Path(result['target_path']);path.write_bytes(tone(8,317))
                    result.update(status='succeeded',sha256=add.digest(path),audio_metadata={'format':{'duration':'8'}})
                with patch.object(add,'STORE',root/'jobs'),patch.object(api,'GENERATED',[item]), \
                     patch.object(add,'read_api_key',return_value='not-a-real-key'),patch.object(add,'validate_key',return_value=True), \
                     patch.object(add,'source_guidance',return_value=timing) as guidance, \
                     patch.object(requests.Session,'post',post),patch.object(AudioPilot,'poll',poll), \
                     patch.object(add,'isolate',side_effect=candidate_fixture),patch('backend.layers.STORE',root/'layers'):
                    client=TestClient(api.app);id=str(uuid.uuid4());path='/api/add-instrument/'+id
                    payload=dict(id=id,source_id=item['id'],instruments=['piano'],role='soft replies',approve_upload_and_cost=True,mode='source_conditioned')
                    self.assertEqual(client.post('/api/add-instrument',json=payload).status_code,202)
                    add.POOL.submit(lambda:None).result(timeout=20)
                    job=client.get(path).json()
                    self.assertEqual(job['status'],'ready',job)
                    self.assertEqual(job['provider_mode'],'audio-to-audio')
                    self.assertTrue(job['source_audio_uploaded'])
                    self.assertEqual(job['provider_request_id'],'b'*64)
                    self.assertEqual(job['source_sha256'],add.digest(original))
                    guidance.assert_called_once_with(original,voice)
                    self.assertEqual(job['playback_sha256'],add.digest(source))
                    self.assertEqual(client.post('/api/add-instrument',json=payload).status_code,202)
                    self.assertEqual(len(calls),1)
                    self.assertEqual(client.post(path+'/accept',json={'confirmed':False}).status_code,422)
                    accepted=client.post(path+'/accept',json={'confirmed':True})
                    self.assertEqual(accepted.status_code,200,accepted.text)
                    layer=next(l for l in accepted.json()['layers'] if l.get('manual_review'))
                    self.assertEqual(layer['manual_review']['provider_mode'],'audio-to-audio')
                    self.assertEqual(layer['manual_review']['provider_generation_id'],'b'*64)
                    self.assertTrue(layer['manual_review']['human_listening_confirmed'])
                    receipt=json.loads((root/'jobs'/uuid.UUID(id).hex/'provider.json').read_text())
                    self.assertEqual(receipt['source_id'],item['id'])
                    self.assertTrue(receipt['source_audio_uploaded'])
                    self.assertNotIn('not-a-real-key',json.dumps(receipt))

    def test_ambiguous_submission_is_not_retried(self):
        with tempfile.TemporaryDirectory(dir=api.DATA_DIR) as temp, \
             patch.object(add,'STORE',Path(temp)),patch.object(add,'source_guidance',return_value={}), \
             patch.object(add,'read_api_key',return_value='test-key'),patch.object(add,'validate_key',return_value=True), \
             patch.object(requests.Session,'post',side_effect=requests.Timeout()) as post, \
             patch.object(add,'isolate') as isolate:
            client=TestClient(api.app); id=str(uuid.uuid4())
            payload=dict(id=id,source_id='jazz',instruments=['piano'],approve_upload_and_cost=True)
            client.post('/api/add-instrument',json=payload)
            add.POOL.submit(lambda:None).result(timeout=10)
            job=client.get('/api/add-instrument/'+id).json()
            self.assertEqual(job['status'],'failed')
            self.assertIsNone(job['source_audio_uploaded'])
            self.assertIsNone(job['provider_request_id'])
            self.assertEqual(client.post('/api/add-instrument',json=payload).json()['status'],'failed')
            post.assert_called_once();isolate.assert_not_called()

    def test_custom_extraction_uses_only_demucs_other_and_keeps_rejection(self):
        from backend import instrument_conditioning as conditioning,layers
        with tempfile.TemporaryDirectory(dir=api.DATA_DIR) as directory:
            root=Path(directory);source=root/'source.wav';source.write_bytes(tone(8))
            folder=root/'job';folder.mkdir();(folder/'preview.wav').write_bytes(tone(8,317))
            job=dict(id=str(uuid.uuid4()),source_id='fixture',instruments=['trumpet'],target_duration=8)
            sound_id='instrument_'+job['id'].replace('-','')
            other=root/sound_id/'demucs'/'other.wav';other.parent.mkdir(parents=True);other.write_bytes(tone(8,225))
            sam=root/sound_id/'sam';sam.mkdir();(sam/'target.wav').write_bytes(tone(8,317))
            def run(service,id,path,kind,prompt='',model='base'):
                if kind=='demucs':
                    self.assertEqual(path,folder/'preview.wav')
                    return 'demucs',dict(model='htdemucs_6s',layers=[{'id':'other','file':'other.wav','silent':False}]),True
                self.assertEqual(path,other)
                self.assertEqual(prompt,'trumpet')
                return 'sam',dict(model='sam-audio-base-fp16'),True
            with patch.object(layers,'STORE',root),patch.object(layers.LayerService,'run',run), \
                 patch.object(layers.LayerService,'quality',return_value={'accepted':False,'reason':'Negligible target energy'}):
                result=conditioning.isolate(source,folder,job,Mock())
                self.assertEqual(result['status'],'comparison_only')
                self.assertEqual(result['attempts'][-1]['input_sha256'],add.digest(other))
                self.assertFalse((folder/'candidate.wav').exists())
