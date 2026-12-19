import copy
import importlib.util
import json
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('merge',ROOT/'scripts/merge_tafsir.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class MergeTests(unittest.TestCase):
    def setUp(self):
        self.base=json.loads((ROOT/'catalogue/base-audios.json').read_text())
        self.config=json.loads((ROOT/'catalogue/sources.json').read_text())
        self.url=self.config['sources'][0]['url']
        self.prefix=self.url.rsplit('/',1)[0]+'/'
        self.documents={self.url:{'schema_version':1,'collections':[]}}
        for y in [2026,2027,3000]:
            self.documents[self.url]['collections'].append({'year':y,'count':2,'file':f'ramadan-tafsir/{y}.json'})
            self.documents[self.prefix+f'ramadan-tafsir/{y}.json']={'year':y,'tracks':[
                {'id':f'{y}-{day}','year':y,'day':day,'title':f'Day {day}','audio_url':f'https://example.org/{y}/{day}.mp3'} for day in [1,2]
            ]}
    def test_future_and_legacy_ids(self):
        rows=m.merge(self.base,self.config,self.documents.__getitem__)
        self.assertEqual(len(rows),485) # 2026 day 2 already exists
        self.assertTrue({x['id'] for x in self.base} <= {x['id'] for x in rows})
        self.assertEqual({x['year'] for x in rows if x['sheikhKey']=='RLemo'},{2026,2027,3000})
        self.assertEqual({x['sheikh'] for x in rows if x['sheikhKey']=='RLemo'},{'Prof. Muhammad Sani Umar R. Lemo'})
        self.assertEqual(len({x['id'] for x in rows}),len(rows))
    def test_incomplete_year(self):
        self.documents[self.url]['collections'][0]['count']=5
        with self.assertRaises(ValueError): m.merge(self.base,self.config,self.documents.__getitem__)
    def test_network_failure(self):
        def fail(url): raise OSError('network unavailable')
        with self.assertRaises(OSError): m.merge(self.base,self.config,fail)
    def test_invalid_url(self):
        self.documents[self.prefix+'ramadan-tafsir/3000.json']['tracks'][0]['audio_url']='file:///data'
        with self.assertRaises(ValueError): m.merge(self.base,self.config,self.documents.__getitem__)
    def test_seed(self):
        rows=json.loads((ROOT/'catalogue/audios.json').read_text())
        self.assertEqual(len(rows),917)
        self.assertEqual(len({r['sheikhKey'] for r in rows}),28)
        self.assertTrue({x['id'] for x in self.base} <= {x['id'] for x in rows})
        self.assertEqual(len({r['id'] for r in rows}),len(rows))
        for r in rows: m.valid(r)

if __name__=='__main__': unittest.main()
