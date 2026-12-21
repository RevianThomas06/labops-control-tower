import tempfile, unittest
from pathlib import Path
from app import generate, ingest, metrics, SITES

class Pipeline(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.csv=Path(self.tmp.name)/'demo.csv'
        self.db=Path(self.tmp.name)/'wh.db'
        generate(self.csv); ingest(self.csv,self.db)

    def test_import_counts_and_repeatability(self):
        d=metrics(self.db)
        self.assertEqual(d['summary']['total'],180)
        self.assertEqual(len(d['rejects']),3)
        self.assertEqual(d['summary']['open']+d['summary']['completed'],180)
        self.assertEqual(sum(x['total'] for x in d['trend']),180)
        self.assertTrue(all(x['late'] or x['billing'] for x in d['issues']))
        ingest(self.csv,self.db)
        self.assertEqual(metrics(self.db),d)

    def test_filters(self):
        d=metrics(self.db,SITES[0])
        self.assertEqual(d['summary']['total'],60)
        self.assertTrue(all(row['site']==SITES[0] for row in d['issues']))
        early=metrics(self.db,asof='2026-10-01')
        self.assertEqual(early['summary']['total'],3)
        self.assertEqual(early['summary']['late'],0)
        self.assertEqual(metrics(self.db,start='2026-12-01')['summary']['total'],0)
        with self.assertRaises(ValueError): metrics(self.db,start='2026-11-01',end='2026-10-01')



    def test_exception_age_and_snapshot(self):
        d=metrics(self.db,asof='2026-11-04')
        days=[r['days_late'] for r in d['issues']]
        self.assertEqual(days,sorted(days,reverse=True))
        self.assertGreater(len(days),0)
        for r in d['issues']:
            self.assertEqual(bool(r['late']),r['days_late']>0)
            if not r['done']:
                self.assertIsNone(r['invoice'])
