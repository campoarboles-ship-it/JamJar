import unittest,json,hashlib
from pathlib import Path
from backend.instruments import mentions
class Suggestions(unittest.TestCase):
    def test_benchmark_source_integrity_and_grouped_transforms(self):
        report=json.loads(Path('data/milestone6/report.json').read_text())
        for path,expected in report['unchanged_source_hashes'].items():
            self.assertEqual(hashlib.sha256(Path(path).read_bytes()).hexdigest(),expected)
        parts=report['cases']['rock_multiple']['after']['result']['components']
        for source in {x['sound_id'] for x in parts}:
            group=[x for x in parts if x['sound_id']==source]
            self.assertEqual(len({(x['tempo_ratio'],x['crop_seconds'],x['gain']) for x in group}),1)
        for case in report['cases'].values():
            self.assertLess(case['after']['metrics']['peak'],1)
    def test_bass_and_exclusions(self):
        for text in ('I love bass guitar','I love base guitar'):
            self.assertEqual({x[1] for x in mentions(text)},{'bass'})
        self.assertEqual({x[1] for x in mentions('Keep bass guitar and piano, but not drums')},{'bass','piano'})
        self.assertEqual({x[1] for x in mentions('No drums, but keep guitar and bass')},{'guitar','bass'})
        self.assertEqual({x[1] for x in mentions('I love electric guitar and bass guitar')},{'guitar','bass'})
if __name__=='__main__':unittest.main()
