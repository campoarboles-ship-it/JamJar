"""Regression coverage for typed batches, reviewed layers and immutable recordings."""
import io
import json
import math
import struct
import tempfile
from pathlib import Path
from unittest.mock import patch
import unittest
import uuid
import wave
from zipfile import ZipFile

from fastapi.testclient import TestClient

import backend.app as api
from backend.voice import base_layer


def tone(length, frequency=221):
    rate=8000
    blob=io.BytesIO()
    with wave.open(blob,'wb') as out:
        out.setparams((1,2,rate,0,'NONE','not compressed'))
        out.writeframes(b''.join(struct.pack('<h',int(5500*math.sin(2*math.pi*frequency*i/rate)))
                                 for i in range(round(rate*length))))
    return blob.getvalue()


class WorkflowTests(unittest.TestCase):
    def test_batch_exact_values_record_and_flow_into_combination(self):
        client=TestClient(api.app)
        rendered=4.125
        submitted=[]

        def generate(prompt,duration,target):
            submitted.append((prompt,duration))
            target.write_bytes(tone(4.25))
            return {'duration_matches_request':False}

        with tempfile.TemporaryDirectory(dir=api.DATA_DIR) as directory:
            root=Path(directory)
            with patch.object(api,'GENERATED_DIR',root/'generated'),patch.object(api,'GENERATED_INDEX',root/'generated/index.json'), \
                 patch.object(api,'GENERATED',[]),patch('backend.layers.STORE',root/'layers'), \
                 patch('backend.combinations.STORE',root/'layers'),patch('backend.combinations.DIRECTORY',root/'renders'), \
                 patch.object(api,'generate_audio_file',side_effect=generate):
                self.assertEqual(client.post('/api/generate',json={'prompt':'p','count':21,'duration':rendered}).status_code,422)
                self.assertEqual(client.post('/api/generate',json={'prompt':'p','count':3,'duration':4.1234}).status_code,422)
                response=client.post('/api/generate',json={'prompt':'Soft guitar in a measured sketch','count':3,'duration':rendered})
                self.assertEqual(response.status_code,200,response.text)
                batch=response.json()['batch']
                self.assertEqual(submitted,[('Soft guitar in a measured sketch',rendered)]*3)
                retry=client.get('/api/generation-batches/'+batch['id']+'?include_references=true').json()
                self.assertEqual((retry['count'],retry['duration'],len(retry['references'])),(3,rendered,3))
                self.assertEqual(retry['references'][0]['duration_deviation_seconds'],.125)
                ingredients=[]
                for ref in retry['references'][:2]:
                    id=ref['id'];duration,peaks=api.metadata(id)
                    base_layer(api.layer_service,id,api.sound_path(id),duration,peaks,'Reference')
                    ingredients.append(dict(sound_id=id,layer_id='original_whole'))
                preview=client.post('/api/combinations',json=dict(components=ingredients,mode='close',preserve_pitch=True,extend_loop=True))
                self.assertEqual(preview.status_code,200,preview.text)
                mix=preview.json()
                self.assertLessEqual(abs(mix['duration']-rendered),1/44100)
                exported=client.get('/api/combinations/'+mix['id']+'/export')
                self.assertEqual(exported.status_code,200,exported.text[:128] if exported.status_code!=200 else '')
                with ZipFile(io.BytesIO(exported.content)) as archive:
                    manifest=json.loads(archive.read('manifest.json'))
                    self.assertEqual(manifest['start_seconds'],0)
                    self.assertEqual(manifest['sample_rate'],44100)
                    self.assertEqual(len(manifest['tracks']),2)
                    for track in manifest['tracks']:
                        self.assertEqual(track['start_seconds'],0)
                        self.assertTrue(archive.read(track['file']).startswith(b'RIFF'))
                    self.assertEqual(archive.read('mix.wav'),client.get('/api/combinations/'+mix['id']+'/audio').content)
                saved=client.post('/api/combinations/'+mix['id']+'/save',json={'name':'Measured sketch'})
                self.assertEqual(saved.status_code,200,saved.text)
                self.assertEqual(saved.json()['target_duration_seconds'],rendered)

    def test_voice_preserves_bytes_and_registers_a_usable_layer(self):
        audio=tone(2.375)
        client=TestClient(api.app)
        with tempfile.TemporaryDirectory(dir=api.DATA_DIR) as directory:
            root=Path(directory)
            with patch.object(api,'GENERATED',[]),patch.object(api,'_save_generated'),patch('backend.voice.DATA_DIR',root), \
                 patch('backend.layers.STORE',root/'layers'):
                denied=client.post('/api/voice-notes',content=b'invalid audio')
                self.assertEqual(denied.status_code,422)
                voice=client.post('/api/voice-notes?name=Test+voice&method=upload',content=audio)
                self.assertEqual(voice.status_code,201,voice.text)
                id=voice.json()['id']
                original=client.get(f'/api/voice-notes/{id}/original')
                self.assertEqual(original.content,audio)
                self.assertLess(abs(voice.json()['duration']-2.375),1/44100)
                catalog=client.get(f'/api/references/{id}/layers').json()
                self.assertEqual([(l['name'],l['usable']) for l in catalog['layers']],[('Voice note',True)])
                preparation=client.post('/api/combinations/prepare/'+id+'?include_estimates=false',json={'annotation':'Keep the voice note'})
                self.assertEqual(preparation.json()['layers'][0]['id'],catalog['layers'][0]['id'])

    def test_independent_candidate_can_be_reviewed_and_undone(self):
        import backend.add_instrument as add
        from backend.test_add_instrument_conditioned import candidate_fixture
        original=api.sound_path('jazz')
        checksum=add.digest(original)
        def provider(source,folder,job):
            audio=folder/'preview.wav'
            audio.write_bytes(tone(15,334))
            return dict(audio_sha256=add.digest(audio),duration=15)
        with tempfile.TemporaryDirectory(dir=api.DATA_DIR) as directory:
            root=Path(directory)
            with patch.object(add,'STORE',root/'jobs'),patch.object(add,'transform',side_effect=provider),patch.object(add,'isolate',side_effect=candidate_fixture),patch('backend.layers.STORE',root/'layers'):
                client=TestClient(api.app)
                for i,name in enumerate(('Violin','Celesta')):
                    id=str(uuid.uuid4())
                    accepted=client.post('/api/add-instrument',json=dict(id=id,source_id='jazz',instruments=[name],
                         mode='source_conditioned',approve_upload_and_cost=True))
                    self.assertEqual(accepted.status_code,202,accepted.text)
                    add.POOL.submit(lambda: None).result(timeout=10)
                    job=client.get(f'/api/add-instrument/{id}').json()
                    self.assertEqual(job['status'],'ready')
                    if i==1:
                        self.assertEqual(client.delete(f'/api/add-instrument/{id}').json()['status'],'discarded')
                        continue
                    review=client.post(f'/api/add-instrument/{id}/accept',json={'confirmed':True,'offset':.125})
                    self.assertEqual(review.status_code,200,review.text)
                    target=next(layer for layer in review.json()['layers'] if layer['name']=='Violin')
                    self.assertEqual(target['status'],'experimental')
                    self.assertTrue(target['usable'])
                layers=client.get('/api/references/jazz/layers').json()['layers']
                self.assertTrue(any(layer['id']==target['id'] for layer in layers))
                undo=client.delete('/api/references/jazz/layer-review/'+target['review_id'])
                self.assertEqual(undo.status_code,200,undo.text)
                self.assertEqual([l['name'] for l in undo.json()['layers']],['Original soundtrack'])
                self.assertEqual(add.digest(original),checksum)

    def test_search_audio_rejects_missing_empty_and_silent_wavs(self):
        from backend.layers import digest, write_json
        original=api.sound_path('jazz')
        with tempfile.TemporaryDirectory(dir=api.DATA_DIR) as directory:
            root=Path(directory)
            with patch('backend.layers.STORE',root):
                client=TestClient(api.app)
                folder=root/'jazz/cached'
                folder.mkdir(parents=True)
                api.layer_service.save('jazz',dict(source_sha256=digest(original),composition=[],auditions=[],
                                       attempts=[dict(instrument='saxophone',run='cached',status='rejected')]))
                target=folder/'target.wav'
                path='/api/references/jazz/search-audio/cached/target'
                silent=tone(2,0)
                for contents, status in ((None,404),(tone(0),422),(silent,422),(tone(.15),422)):
                    if contents is not None:
                        target.write_bytes(contents)
                    write_json(folder/'manifest.json',dict(model='sam-audio-base',source_sha256=digest(original),
                               layers=[dict(id='target',file='target.wav',sha256=digest(target) if target.exists() else '')]))
                    response=client.post(path)
                    self.assertEqual(response.status_code,status,response.text)
                    self.assertEqual(api.layer_service.state('jazz')['composition'],[])
