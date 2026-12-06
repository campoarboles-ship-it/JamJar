import time
import unittest
from threading import Event
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.app import app, _row, ROOT
from backend.layers import LayerService

class PreparationTests(unittest.TestCase):
    def test_saved_repeat_and_delay_recipe_preserves_ingredients(self):
        client=TestClient(app)
        components=[]
        for id,name in [('generated_a8b0128c9932','guitar'),('generated_a5ffa198794d','drums')]:
            layer=next(x for x in client.get(f'/api/references/{id}/layers').json()['layers'] if x['name']==name)
            components.append(dict(sound_id=id,layer_id=layer['id'],desync=name=='guitar',
                                   delay_seconds=.35 if name=='guitar' else 0))
        request=dict(components=components,extend_loop=True,region_seconds=4,mode='close')
        preflight=client.post('/api/combinations?preview_only=true',json=request)
        self.assertEqual(preflight.status_code,200,preflight.text)
        self.assertTrue(any('repeat' in warning for warning in preflight.json()['warnings']))
        render=client.post('/api/combinations',json=request)
        self.assertEqual(render.status_code,200,render.text)
        preview=render.json()
        self.assertEqual(preview['duration'],15)
        saved=client.post(f"/api/combinations/{preview['id']}/save",json={'name':'Rock repeat study'}).json()
        lineage=next(s for s in client.get('/api/sounds').json() if s['id']==saved['id'])['lineage']
        self.assertEqual(lineage['recipe']['components'],components)
        guitar=next(p for p in lineage['components'] if p['name']=='guitar')
        self.assertEqual((guitar['delay_seconds'],guitar['loop_count']),(.35,3))
        self.assertEqual(len(client.get(f"/api/references/{saved['id']}/layers").json()['layers']),2)

    def test_queue_deduplicates_and_retries_failure(self):
        service=LayerService(lambda id: ROOT/_row(id)['path'])
        entered,release=Event(),Event()
        def fail(*args,**kwargs):
            entered.set()
            if not release.wait(2): raise AssertionError('test timed out')
            raise ValueError('fixture failure')
        with patch('backend.layers.PREPARATIONS',{}),patch.object(service,'catalog',return_value={'layers':[],'analysis':None}),patch.object(service,'analyze',side_effect=fail) as work:
            self.assertEqual(service.preparation('jazz',enqueue=True)['status'],'queued')
            self.assertTrue(entered.wait(2))
            self.assertEqual(service.preparation('jazz',enqueue=True)['status'],'running')
            self.assertEqual(work.call_count,1)
            release.set()
            deadline=time.monotonic()+2
            while service.preparation('jazz')['status']=='running' and time.monotonic()<deadline:time.sleep(.01)
            self.assertEqual(service.preparation('jazz',enqueue=True)['status'],'failed')
            self.assertEqual(work.call_count,1)
            work.side_effect=None;work.return_value={'cached':True}
            self.assertEqual(service.preparation('jazz',enqueue=True,retry=True)['status'],'queued')
            while service.preparation('jazz')['status']!='completed' and time.monotonic()<deadline:time.sleep(.01)
            self.assertEqual(work.call_count,2)
            self.assertEqual(service.preparation('jazz')['status'],'completed')

    def test_catalog_filters_both_views_with_same_quality_and_assets(self):
        client=TestClient(app);id='generated_f26ab518ef63'
        with patch.object(LayerService,'analyze',side_effect=AssertionError('must reuse cache')):
            first=client.get(f'/api/references/{id}/layers').json()
            second=client.post(f'/api/combinations/prepare/{id}?include_estimates=false',json={'annotation':'electric guitar and base guitar without drums'}).json()
            all_layers=client.get(f'/api/references/{id}/layers?show_all=true').json()['layers']
        self.assertTrue(second['preparation']['cached'])
        self.assertEqual([(x['id'],x['audio_url'],x['status']) for x in first['layers']],
                         [(x['id'],x['audio_url'],x['status']) for x in second['layers']])
        self.assertEqual({x['name'] for x in second['layers'] if x['suggested']},{'bass','guitar'})
        self.assertFalse(any(x['status']=='silent' for x in first['layers']))
        self.assertTrue(any(x['status']=='silent' for x in all_layers))
