import json
import tempfile
import unittest
import uuid
from pathlib import Path
from threading import Event
from unittest.mock import patch

from fastapi.testclient import TestClient

import backend.app as api
import backend.add_instrument as add
from backend.layers import LayerService, PREPARATION_POOL, digest, write_json
from backend.sam_worker import SamWorker


class RepairTests(unittest.TestCase):
    def test_progressive_batch_snapshot_includes_only_its_available_wavs(self):
        client = TestClient(api.app)
        batch_id = uuid.uuid4()
        with tempfile.TemporaryDirectory(dir=api.DATA_DIR) as temp:
            root = Path(temp)
            audio = root/'fixture.wav'
            audio.write_bytes(api.sound_path('jazz').read_bytes())
            row = dict(id='fixture-progressive-jazz', title='First reference', description='', tags='',
                       path=str(audio.relative_to(api.ROOT)), batch_id=batch_id.hex, batch_order=0,
                       provenance='Test fixture')
            absent = dict(row,id='fixture-unavailable',batch_order=1,
                          path=str((root/'absent.wav').relative_to(api.ROOT)))
            unrelated = dict(row,id='fixture-unrelated',batch_id=uuid.uuid4().hex)
            with patch.object(api,'GENERATED_DIR',root), patch.object(api,'GENERATED',[row,absent,unrelated]):
                path = api.batch_path(batch_id)
                path.parent.mkdir()
                write_json(path,dict(id=batch_id.hex,prompt='Warm jazz',count=5,status='partial'))
                result = client.get(f'/api/generation-batches/{batch_id}?include_references=true').json()
                self.assertEqual((result['prompt'],result['count']),('Warm jazz',5))
                self.assertEqual([item['id'] for item in result['references']],[row['id']])

    def test_worker_loses_a_crashed_job_and_can_start_again(self):
        from unittest.mock import MagicMock
        worker = SamWorker()
        first, second = MagicMock(), MagicMock()
        first.poll.return_value = second.poll.return_value = None
        try:
            with patch('backend.sam_worker.subprocess.Popen',side_effect=[first,second]), \
                 patch.object(worker,'_receive',side_effect=[{'ready':True},ValueError('crash'),{'ready':True},{'ok':True}]):
                with self.assertRaises(ValueError):
                    worker.run('source','first','saxophone','base',{})
                first.kill.assert_called_once()
                self.assertIsNone(worker.process)
                worker.run('source','second','saxophone','base',{})
                self.assertIs(worker.process,second)
        finally:
            worker.close()

    def test_add_instrument_consent_idempotency_and_immutable_mix(self):
        from backend.test_add_instrument_conditioned import candidate_fixture
        original = api.sound_path('jazz')
        checksum = digest(original)
        client = TestClient(api.app)
        entered, release = Event(), Event()

        def fake_transform(source, folder, job):
            entered.set()
            if not release.wait(4):
                raise RuntimeError('test did not release the provider')
            self.assertEqual(job['source_sha256'], checksum)
            target = folder/'preview.wav'
            target.write_bytes(source.read_bytes())
            return dict(audio_sha256=digest(target), duration=15, provider_seconds=.01)

        with tempfile.TemporaryDirectory(dir=api.DATA_DIR) as temp, \
             patch.object(add,'STORE',Path(temp)), patch.object(api,'GENERATED',[]), \
             patch.object(api,'_save_generated'), patch.object(add,'transform',side_effect=fake_transform) as generate, \
             patch.object(add,'isolate',side_effect=candidate_fixture):
            request = dict(id=str(uuid.uuid4()), source_id='jazz', instruments=['Piano',' Trumpet '],
                           approve_upload_and_cost=False)
            path = '/api/add-instrument'
            self.assertEqual(client.post(path,json=request).status_code,422)
            request['approve_upload_and_cost'] = True
            url = path+'/'+request['id']
            self.assertEqual(client.post(path,json={**request,'mode':'transformed_mix'}).status_code,422)
            self.assertEqual(client.post(path,json=request).status_code,202)
            try:
                self.assertTrue(entered.wait(4))
                self.assertEqual(client.post(path,json=request).status_code,202)
                self.assertEqual(client.post(path,json={**request,'role':'changed'}).status_code,409)
                self.assertEqual(client.post(path,json={**request,'id':str(uuid.uuid4())}).status_code,409)
            finally:
                release.set()
            add.POOL.submit(lambda:None).result(timeout=6)
            response = client.get(url).json()
            self.assertEqual(response['status'],'ready')
            self.assertFalse(response['layer_eligible'])
            self.assertEqual(response['instruments'],['piano','trumpet'])
            self.assertEqual(client.get(url+'/audio').content,original.read_bytes())
            self.assertIn('original waveform',response['candidate_check']['block'])
            self.assertEqual(client.post(url+'/save').status_code,200)
            # A historical approved transformation still opens and saves with its original lineage.
            archived = Path(temp)/uuid.UUID(request['id']).hex/'job.json'
            previous = json.loads(archived.read_text())
            previous['kind'] = 'transformed_mix'
            archived.write_text(json.dumps(previous))
            saved = client.post(url+'/save').json()
            self.assertEqual(saved['lineage']['parent_sound_ids'],['jazz'])
            self.assertEqual(saved['lineage']['source_sha256'],checksum)
            self.assertEqual(client.post(url+'/save').json()['id'],saved['id'])
            self.assertEqual(len(api.GENERATED),1)
            self.assertEqual(generate.call_count,1)
        self.assertEqual(digest(original),checksum)

    def test_failed_add_instrument_cannot_be_saved_or_resubmitted(self):
        client = TestClient(api.app)
        path = '/api/add-instrument'
        request = dict(id=str(uuid.uuid4()),source_id='jazz',instruments=['piano'],approve_upload_and_cost=True)
        url = path+'/'+request['id']
        with tempfile.TemporaryDirectory(dir=api.DATA_DIR) as temp, patch.object(add,'STORE',Path(temp)), \
             patch.object(add,'transform',side_effect=TimeoutError('unknown submission outcome')) as generate:
            self.assertEqual(client.post(path,json=request).status_code,202)
            add.POOL.submit(lambda:None).result(timeout=6)
            self.assertEqual(client.get(url).json()['status'],'failed')
            self.assertEqual(client.post(url+'/save').status_code,409)
            self.assertEqual(client.post(path,json=request).json()['status'],'failed')
            self.assertEqual(client.get(url+'/audio').status_code,404)
            self.assertEqual(generate.call_count,1)

    def test_cancelled_queue_entry_cannot_reappear(self):
        release = Event()
        PREPARATION_POOL.submit(release.wait,4)
        with tempfile.TemporaryDirectory(dir=api.DATA_DIR) as temp, patch('backend.layers.PREPARATIONS',{}):
            source = Path(temp)/'source.wav'
            source.write_bytes(b'fixture')
            service = LayerService(lambda _:source)
            with patch.object(service,'catalog',return_value={'analysis':None,'layers':[]}), \
                 patch.object(service,'analyze',return_value={'cached':True,'analysis':None}) as analyze:
                try:
                    self.assertEqual(service.preparation('fixture',enqueue=True)['status'],'queued')
                    self.assertEqual(service.cancel_preparation('fixture')['status'],'cancelled')
                    self.assertEqual(service.preparation('fixture',enqueue=True)['status'],'cancelled')
                    self.assertEqual(service.preparation('fixture',enqueue=True,retry=True)['status'],'queued')
                finally:
                    release.set()
                PREPARATION_POOL.submit(lambda:None).result(timeout=6)
                self.assertEqual(service.preparation('fixture')['status'],'completed')
                analyze.assert_called_once()

    def test_sam_cache_miss_when_quality_version_changes(self):
        from backend.layers import SAM_CACHE_SETTINGS, SAM_CACHE_VERSION
        import hashlib
        with tempfile.TemporaryDirectory(dir=api.DATA_DIR) as temp, patch('backend.layers.STORE',Path(temp)):
            root=Path(temp)
            source=root/'source.wav';source.write_bytes(b'source')
            checksum=digest(source)
            service=LayerService(lambda _:source)
            def cached():
                signature=hashlib.sha256((checksum+'samsaxophonebase'+
                                          json.dumps([SAM_CACHE_VERSION,SAM_CACHE_SETTINGS],sort_keys=True)).encode()).hexdigest()[:20]
                folder=root/'fixture'/f'{signature}_abcd'
                folder.mkdir(parents=True)
                file=folder/'target.wav';file.write_bytes(b'target')
                residual=folder/'residual.wav';residual.write_bytes(b'residual')
                write_json(folder/'manifest.json',dict(model='sam-audio-base-fp16',prompt='saxophone',
                           source_sha256=checksum,settings=SAM_CACHE_SETTINGS,cache_version=SAM_CACHE_VERSION,
                           layers=[dict(id='target',file=file.name,sha256=digest(file)),
                                   dict(id='residual',file=residual.name,sha256=digest(residual))]))
            cached()
            with patch('backend.layers.SAM_WORKER.run',side_effect=OSError('test prevents inference')) as run:
                self.assertTrue(service.run('fixture',source,'sam','saxophone')[2])
                run.assert_not_called()
                with patch('backend.layers.SAM_CACHE_VERSION','changed'):
                    from fastapi import HTTPException
                    with self.assertRaises(HTTPException):
                        service.run('fixture', source, 'sam', 'saxophone')
                run.assert_called_once()

    def test_rejected_sam_quality_is_rechecked_when_signal_version_changes(self):
        from subprocess import CompletedProcess
        with tempfile.TemporaryDirectory() as temp, patch('backend.layers.STORE',Path(temp)):
            folder=Path(temp)/'fixture'/'run'
            folder.mkdir(parents=True)
            data={'quality':{'accepted':False,'reason':'Old decision','signal_check_version':1}}
            revised={'accepted':False,'reason':'Negligible target energy','signal_check_version':2}
            with patch('backend.layers.subprocess.run',return_value=CompletedProcess([],0,json.dumps(revised).encode())) as check:
                quality=LayerService(lambda _:Path(temp)/'source.wav').quality('fixture',Path(temp)/'source.wav','run',data)
            check.assert_called_once()
            self.assertEqual(quality,revised)
            self.assertEqual(json.loads((folder/'manifest.json').read_text())['quality'],revised)

    def test_stale_input_cannot_publish_model_output(self):
        from fastapi import HTTPException
        with tempfile.TemporaryDirectory(dir=api.DATA_DIR) as temp, patch('backend.layers.STORE',Path(temp)):
            root=Path(temp)
            source=root/'source.wav';source.write_bytes(b'source')
            residual=root/'other.wav';residual.write_bytes(b'residual')
            service=LayerService(lambda _:source)
            original=digest(source)
            input_hash=digest(residual)

            def mutate_input(args, **kwargs):
                staging=Path(args[3])
                staging.mkdir()
                write_json(staging/'manifest.json',dict(source_sha256=input_hash))
                residual.write_bytes(b'changed during read')

            with patch('backend.layers.SAM_PERSIST',False), patch('backend.layers.subprocess.run',side_effect=mutate_input):
                with self.assertRaises(HTTPException) as raised:
                    service.run('fixture',residual,'sam','saxophone')
            self.assertEqual(raised.exception.status_code,409)
            self.assertEqual(service.manifests('fixture'),{})
            self.assertEqual(digest(source),original)

    def test_successful_sam_process_without_wav_pair_does_not_replace_background(self):
        with tempfile.TemporaryDirectory(dir=api.DATA_DIR) as temp, patch('backend.layers.STORE',Path(temp)):
            root=Path(temp)
            source=root/'source.wav'
            source.write_bytes(b'fixture')
            service=LayerService(lambda _:source)
            background=dict(run='demucs',file='other.wav',background=True)
            original=root/'fixture'/'demucs'
            original.mkdir(parents=True)
            input_audio=original/'other.wav'
            input_audio.write_bytes(b'demucs residual')
            write_json(original/'manifest.json',dict(model='htdemucs_6s',source_sha256=digest(source),
                       layers=[dict(id='other',file='other.wav')]))
            state=dict(composition=[background])
            attempt=dict(prompt='saxophone',instrument='saxophone',status='running')
            with patch.object(service,'run',return_value=('phantom',{'quality':{'accepted':True},'layers':[]},False)), \
                 patch.object(service,'quality') as quality:
                service.peel('fixture',state,attempt)
                quality.assert_not_called()
            self.assertEqual(attempt['status'],'failed')
            self.assertIn('both WAVs',attempt['reason'])
            self.assertEqual(state['composition'],[background])
            self.assertEqual(input_audio.read_bytes(),b'demucs residual')


if __name__ == '__main__':
    unittest.main()
