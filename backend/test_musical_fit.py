"""Regression coverage for coordinated prompts, conservative advice and original exports."""
from hashlib import sha256
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from zipfile import ZipFile

from fastapi.testclient import TestClient

import backend.app as api
from backend import layers
from backend.batch_plan import active_plan, plan_batch
from backend.compatibility import assess
from backend.test_layer_workflow import tone
from experiments.add_instrument_pilot import AudioPilot, ENDPOINT


class MusicalFitTest(unittest.TestCase):
    def test_coordinated_batch_retains_brief_and_submits_exact_count(self):
        brief='Dreamy piano at 90–95 BPM in F minor and 3/4'
        plan=plan_batch(brief,20)
        self.assertEqual(len(set(plan['provider_prompts'])),20)
        self.assertEqual(plan['settings']['tempo'],'93 BPM')
        self.assertEqual(plan['settings']['key'],'F minor')
        self.assertEqual(plan['settings']['meter'],'3/4')
        calls=[]
        def provider(prompt, duration, target):
            calls.append((prompt,duration))
            target.write_bytes(tone(duration))
            return {}
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            with patch.dict('os.environ',{},clear=True), \
                 patch.object(api,'ROOT',root),patch.object(api,'GENERATED_DIR',root), \
                 patch.object(api,'GENERATED_INDEX',root/'index.json'), \
                 patch.object(api,'GENERATED',[]),patch.object(api,'generate_audio_file',side_effect=provider):
                response=TestClient(api.app).post('/api/generate',json=dict(prompt=brief,count=3,duration=4.125))
                self.assertEqual(response.status_code,200,response.text)
                batch=response.json()['batch']
                self.assertEqual(batch['prompt'],brief)
                self.assertCountEqual(calls,[(prompt,4.125) for prompt in plan['provider_prompts'][:3]])
                for item in api.GENERATED:
                    self.assertEqual(item['prompt'],brief)
                    self.assertEqual(item['generation']['provider_prompt'],plan['provider_prompts'][item['batch_order']])

    def test_coordinated_batch_is_default_only_for_multiple_songs(self):
        brief='A rock song at 120 BPM'
        with patch.dict('os.environ',{},clear=True):
            self.assertEqual(active_plan(brief,2)['version'],'coordinated-1')
            self.assertEqual(active_plan(brief,1),dict(version='independent',provider_prompts=[brief]))
        with patch.dict('os.environ',{'JAMJAR_COORDINATED_BATCH':'0'}):
            self.assertEqual(active_plan(brief,2),dict(version='independent',provider_prompts=[brief,brief]))

    def test_advice_flags_archived_jazz_style_residual_and_large_tempo_gap(self):
        def estimate(bpm):
            return dict(bpm=bpm,beat=.07,key=5,mode='major',key_confidence=.86)
        parts=[dict(sound_id='a',name='Saxophone search · remaining audio',duration=20,
                    layer_provenance={'sam_run':'cached','candidate':'residual'}),
               dict(sound_id='b',name='bass',duration=20)]
        recipe=dict(mode='balanced',extend_loop=True)
        advice=assess(parts,dict(a=estimate(161.5),b=estimate(107.67)),recipe)
        self.assertIn('likely to drift',advice['phrase_compatibility'])
        self.assertTrue(any('SAM search input or remainder' in warning for warning in advice['warnings']))
        control=assess([dict(sound_id='a',name='drums'),dict(sound_id='b',name='guitar')],
                        dict(a=estimate(123.05),b=estimate(117.45)),recipe)
        self.assertEqual(control['rhythm_conflicts'],[])

    def test_reference_archive_preserves_original_and_fits_usable_layer(self):
        with tempfile.TemporaryDirectory(dir=api.DATA_DIR) as directory:
            root=Path(directory)
            source=root/'source.wav'
            source.write_bytes(tone(2))
            row=dict(id='export-fixture',title='Demo / ../../',path=str(source.relative_to(api.ROOT)),
                     provenance='Test fixture')
            other=api.sound_path('jazz')
            with patch.object(api,'GENERATED',[row]),patch.object(layers,'STORE',root/'layers'):
                folder=layers.STORE/row['id']/'sam'
                folder.mkdir(parents=True)
                layer=folder/'target.wav'
                layer.write_bytes(tone(1.5,330))
                diagnostic=folder/'residual.wav'
                diagnostic.write_bytes(tone(2,440))
                checksum=layers.digest(source)
                layers.write_json(folder/'manifest.json',dict(model='fixture',source_sha256=checksum,
                    layers=[dict(id='target',file=layer.name,name='Estimated piano',sha256=layers.digest(layer)),
                            dict(id='residual',file=diagnostic.name,name='Rejected estimate')]))
                api.layer_service.save(row['id'],dict(source_sha256=checksum,
                    composition=[dict(run='sam',file=layer.name,automatic=True)],
                    auditions=[dict(run='sam',file=diagnostic.name,rejected=True,audition=True)]))
                client=TestClient(api.app)
                response=client.get('/api/moodboard/export',params=[('ids',row['id']),('ids','jazz'),('include_layers','true')])
                self.assertEqual(response.status_code,200,response.text[:200] if response.status_code!=200 else '')
                with ZipFile(io.BytesIO(response.content)) as zipped:
                    first,second=json.loads(zipped.read('manifest.json'))['references']
                    self.assertEqual(zipped.read(first['file']),source.read_bytes())
                    self.assertEqual(zipped.read(second['file']),other.read_bytes())
                    self.assertTrue(all('..' not in name for name in zipped.namelist()))
                    track,=first['layers']
                    self.assertEqual((track['sample_rate'],track['frames'],track['start_seconds']),(8000,16000,0))
                    self.assertEqual(track['sha256'],sha256(zipped.read(track['file'])).hexdigest())
                    self.assertTrue(track['resampled_or_fitted'])
                    self.assertEqual(layers.digest(source),checksum)

    def test_conditioned_adapter_sends_wav_once_to_audio_endpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            folder=Path(directory)
            source=folder/'input.wav'
            source.write_bytes(tone(6))
            session=Mock(headers={})
            report=dict(sounds={'voice':dict(parameters={'strength':.35,'duration':6},events=[])})
            def submit(endpoint,files,**options):
                self.assertEqual(endpoint,ENDPOINT)
                self.assertEqual(files['audio'][1].read(),source.read_bytes())
                self.assertEqual(files['strength'],(None,'0.35'))
                self.assertFalse(options['allow_redirects'])
                return Mock(status_code=202,headers={},json=lambda:{'id':'a'*64})
            session.post.side_effect=submit
            AudioPilot('test-key',folder/'report.json',report,source=source,session=session).submit('voice')
            session.post.assert_called_once()
            self.assertEqual(report['sounds']['voice']['generation_id'],'a'*64)
