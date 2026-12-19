"""Network-free checks. Run on every publication."""
import unittest
from pathlib import Path
import tempfile, json, hashlib
import feeds,update

class Report(unittest.TestCase):
    def setUp(self):
        self.base=update.seed()
        self.time=self.base['updatedAt']
        self.log=dict(status='ok',name='test',checked=1,matched=1,added=0)
        self.testrow=feeds.row('测试','学术题录','Marine coating research test 123','https://example.org/paper',stream='ship',doi='10.1234/qx')
    def test_queries(self):
        self.assertEqual(len(feeds.SOURCES),30)
        self.assertEqual(len(set(s[0] for s in feeds.SOURCES)),30)
        self.assertIsNone(feeds.classify('Blasting for dental implant roughness',True))
        self.assertIsNone(feeds.classify('Ceiling painting robot trajectory planning',True))
        self.assertIsNone(feeds.classify('Grain crushing by tunnel blasting robot',True))
        self.assertEqual(feeds.classify('Robotic grit blasting of steel bridges',True)['stream'],'cross')
        self.assertEqual(feeds.classify('Real-time acoustic monitoring of laser paint removal',True)['stream'],'cross')
        self.assertEqual(feeds.classify('Underwater ship hull antifouling coating',False)['stream'],'ship')
        self.assertIsNone(feeds.classify('Underwater ship hull antifouling coating',True))
        self.assertTrue(feeds.relevant('造船企业发布船舶涂装机器人'))
    def test_merging(self):
        batch=[(self.log,[self.testrow,dict(self.testrow,id='different',url='https://example.org/b'),self.base['records'][0]])]
        d=update.join(self.base,None,batch,self.time)
        self.assertEqual(d['count'],1)
        self.assertEqual(len(d['run']['ids']),1)
        e=update.join(self.base,d,batch,self.time)
        self.assertEqual(e['run']['ids'],[])
        self.assertEqual(e['digest'],d['digest'])
        self.assertEqual(e['lastBatch'],d['lastBatch'])
        e['records']=[]
        with self.assertRaises(ValueError):update.checked(e,self.base)
    def test_failed(self):
        fail=(dict(self.log,status='failed'),[])
        d=update.join(self.base,None,[(self.log,[self.testrow]),fail],self.time)
        self.assertEqual(d['run']['status'],'partial')
        e=update.join(self.base,d,[fail],'2030-01-01T00:00:00+08:00')
        self.assertEqual(e['run']['status'],'failed')
        self.assertEqual(e['updatedAt'],d['updatedAt'])
        self.assertEqual(e['records'],d['records'])
    def test_versioned_files(self):
        rows=[feeds.row('测试','学术题录','条目'+str(i),'https://example.org/'+str(i),stream='ship') for i in range(65)]
        doc=update.join(self.base,None,[(self.log,rows)],self.time)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            obj=update.publish(doc,p)
            self.assertEqual([v[1] for v in obj['parts']],[64,1])
            for key,n in obj['parts']:
                b=(p/'data'/(key+'.json')).read_bytes()
                self.assertEqual(hashlib.sha256(b).hexdigest(),key)
                self.assertEqual(len(json.loads(b)),n)
            self.assertFalse((p/'scripts').exists())
            self.assertFalse((p/'data'/'state.json').exists())
            self.assertEqual(obj,json.loads((p/'data'/'latest.json').read_bytes()))
    def test_no_device_scraping(self):
        app=(update.ROOT/'index.html').read_text().split('<script>')[1]
        for item in ['api.crossref.org','api.openalex.org','news.google.com/rss','OPENALEX_API_KEY']:
            self.assertNotIn(item,app)
        self.assertIn('latest.json',app)
        self.assertIn("fetch('./data/'",app)

if __name__=='__main__':unittest.main()
