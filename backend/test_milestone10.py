import hashlib
import tempfile
import time
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import patch

from fastapi.testclient import TestClient
import backend.app as api
from backend.layers import LayerService, write_json
from experiments.test_generation import ExperimentError


class DiscoveryTests(unittest.TestCase):
    def test_only_demucs_other_is_used_after_an_accepted_split(self):
        with tempfile.TemporaryDirectory(dir=api.DATA_DIR) as directory:
            root=Path(directory)
            source=root/'fixture.wav'; source.write_bytes(b'source')
            original=hashlib.sha256(source.read_bytes()).hexdigest()
            service=LayerService(lambda _:source,lambda _:{'prompt':'flute and acoustic guitar'})
            entered,release=Event(),Event()
            inputs=[]

            def fake_run(id,path,kind,prompt='',model='base'):
                index=len(inputs); inputs.append((path.name,prompt))
                names=['guitar','other'] if kind=='demucs' else ['target','residual']
                folder=root/id/f'run-{index}';folder.mkdir(parents=True)
                layers=[]
                for name in names:
                    file=folder/f'{name}.wav';file.write_bytes((str(index)+name).encode())
                    layers.append(dict(id=name,name=name,file=file.name,custom=kind=='sam',
                                       silent=False,relative_db=-10,residual=name=='residual',duration=15))
                manifest=dict(source_sha256=original,model='htdemucs_6s' if kind=='demucs' else 'sam-audio-base-fp16',
                              layers=layers,processing_seconds=0.02)
                write_json(folder/'manifest.json',manifest)
                if index==1:
                    entered.set()
                    if not release.wait(3):raise RuntimeError('Test did not release the model')
                return folder.name,manifest,False

            with patch('backend.layers.STORE',root),patch('backend.layers.PREPARATIONS',{}), \
                 patch.object(service,'run',side_effect=fake_run),patch.object(service,'quality',return_value={'accepted':True}):
                service.preparation('sample','I love the saxophone',enqueue=True)
                try:
                    self.assertTrue(entered.wait(3))
                    revision=service.catalog('sample')['revision']
                    self.assertEqual(service.preparation('sample',enqueue=True)['stage'],'additional')
                    self.assertEqual([x['name'] for x in service.catalog('sample')['layers']],['guitar','Background / Other'])
                finally:release.set()
                deadline=time.monotonic()+3
                while service.preparation('sample')['status']=='running' and time.monotonic()<deadline:time.sleep(.02)
                result=service.catalog('sample',show_all=False)
                self.assertEqual(service.preparation('sample',enqueue=True)['status'],'completed')
                self.assertEqual(inputs,[('fixture.wav',''),('other.wav','saxophone')])
                self.assertNotEqual(revision,result['revision'])
                self.assertEqual([x['name'] for x in result['layers']],['guitar','Saxophone','Background / Other'])
                audition=service.extract('sample','flute','residual')
                self.assertEqual(audition['extraction']['status'],'audition')
                self.assertEqual(inputs[-1],('other.wav','flute'))
                self.assertEqual(service.catalog('sample')['analysis']['composition'],result['analysis']['composition'])
                from fastapi import HTTPException
                for mode in ('original','stem'):
                    with self.assertRaises(HTTPException) as rejection:
                        service.extract('sample','saxophone',mode)
                    self.assertEqual(rejection.exception.status_code,422)
                self.assertEqual(len(inputs),3)
                with patch('backend.search_layers.matching_layer',return_value={'name':'guitar','correlation':.96}):
                    duplicate=service.extract('sample','trumpet','residual')
                self.assertEqual(duplicate['extraction']['status'],'rejected')
                self.assertEqual(duplicate['extraction']['matching_layer']['name'],'guitar')
                self.assertEqual(duplicate['analysis']['composition'],result['analysis']['composition'])
                self.assertEqual(inputs[-1],('other.wav','trumpet'))
                self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),original)

    def test_orphaned_running_attempt_can_be_resumed(self):
        with tempfile.TemporaryDirectory(dir=api.DATA_DIR) as directory:
            root=Path(directory);source=root/'fixture.wav';source.write_bytes(b'source')
            service=LayerService(lambda _:source,lambda _:{'prompt':'saxophone'})
            state=dict(composition=[dict(background=True,file='other.wav')],meaningful=[],attempts=[dict(instrument='saxophone',status='running')])
            with patch.object(service,'catalog',return_value={'layers':[{'usable':True}],'analysis':state}),patch('backend.layers.PREPARATIONS',{}):
                self.assertEqual(service.preparation('sample')['status'],'failed')
                self.assertEqual(state['next_candidate']['instrument'],'saxophone')


class GenerationBatchTests(unittest.TestCase):
    def test_partial_batch_and_failed_batch_are_not_replaced_or_resubmitted(self):
        with tempfile.TemporaryDirectory(dir=api.DATA_DIR) as directory:
            with patch.object(api,'GENERATED_DIR',Path(directory)),patch.object(api,'GENERATED',[]), \
                 patch.object(api,'_save_generated'),patch.object(api,'_public_sound',side_effect=lambda row:row), \
                 patch.object(api,'generate_audio_file',side_effect=[{},ExperimentError('failed'),ExperimentError('failed'),ExperimentError('failed')]) as generate:
                client=TestClient(api.app)
                first=client.post('/api/generate',json={'prompt':'Jazz','count':2})
                self.assertEqual(first.status_code,200)
                batch=first.json()['batch']
                self.assertEqual((batch['prompt'],batch['count'],batch['status']),('Jazz',2,'partial'))
                self.assertEqual(len(batch['reference_ids']),1)
                failed=client.post('/api/generate',json={'prompt':'Rock','count':2})
                self.assertEqual(failed.status_code,502)
                history=client.get('/api/generation-batches').json()
                self.assertEqual({row['prompt']:row['status'] for row in history},{'Jazz':'partial','Rock':'failed'})
                self.assertEqual(client.get('/api/generation-batches/'+batch['id']).json()['reference_ids'],batch['reference_ids'])
                retry=client.post('/api/generate',json={'batch_id':batch['id'],'prompt':'Jazz','count':2})
                self.assertEqual(retry.status_code,409);self.assertEqual(generate.call_count,4)

    def test_pilot_returns_a_mix_without_layer_save_capability(self):
        pilot={'parameters':{'model':'stable-audio-3'},'audio_metadata':{'format':{'duration':'15'}}}
        with patch.object(api,'add_instrument_pilot',return_value=(pilot,None)):
            response=TestClient(api.app).get('/api/experiments/add-instrument').json()
        self.assertEqual(response['kind'],'transformed_mix')
        self.assertFalse(response['layer_eligible'])
