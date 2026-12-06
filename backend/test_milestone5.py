"""Integration check using cached real stems; never invokes generation/separation."""
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.app import app,ROOT
from backend.layers import digest

class CombineTest(unittest.TestCase):
    def test_real_mix_cache_save_lineage(self):
        client=TestClient(app); chosen=[]; hashes={}
        for id,name in [('generated_f26ab518ef63','guitar'),('generated_4858e3ff2833','drums')]:
            with patch('backend.layers.LayerService.run',side_effect=AssertionError('No new models')):
                response=client.post('/api/combinations/prepare/'+id,json={'annotation':'I love the '+name})
            self.assertEqual(response.status_code,200,response.text)
            layer=next(x for x in response.json()['layers'] if x['name']==name)
            self.assertTrue(layer['suggested']); chosen.append(dict(sound_id=id,layer_id=layer['id']))
            path=ROOT/'data/separated'/id/('/'.join(layer['audio_url'].split('/')[-2:])); hashes[path]=digest(path)
        payload=dict(components=chosen,mode='balanced',annotations={})
        result=client.post('/api/combinations',json=payload)
        self.assertEqual(result.status_code,200,result.text); data=result.json()
        self.assertGreater(data['duration'],3); self.assertLessEqual(data['peak'],.951)
        self.assertTrue(client.post('/api/combinations',json=payload).json()['cached'])
        saved=client.post('/api/combinations/'+data['id']+'/save').json()
        self.assertTrue(saved['id'].startswith('combined_'))
        self.assertEqual(client.get(saved['audio_url']).status_code,200)
        with patch('backend.layers.LayerService.run',side_effect=AssertionError('No new models')):
            layers=client.post('/api/references/'+saved['id']+'/analyze',json={})
            self.assertEqual(layers.status_code,200,layers.text)
            self.assertEqual(len(layers.json()['layers']),2)
        for path,hash in hashes.items(): self.assertEqual(digest(path),hash)
        print('COMBINATION',data['id'],data['duration'],data['timings'])
        for c in data['components']: print(c['name'],c['analysis'],c['tempo_ratio'],c['semitones'])

if __name__=='__main__': unittest.main()
