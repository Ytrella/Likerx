import unittest
import numpy as np
import bench
class Check(unittest.TestCase):
    def test_locked(self):
        bench.verify(bench.HERE,bench.LOCK)
    def test_exclude_urls(self):
        for s in ('https://example.invalid/path','www.example.invalid 123!','🙂 12'):
            self.assertFalse(bench.allowed(s))
        self.assertTrue(bench.allowed('учёба'))
    def test_decisions(self):
        self.assertEqual(bench.decide(np.array([.60,.57,.56]),.56),([0,1,2],{0,1}))
        self.assertEqual(bench.decide(np.array([.70,.60]),.56),([0,1],{0}))
        self.assertEqual(bench.decide(np.array([.55,.54]),.56),([0,1],set()))
        self.assertEqual(bench.decide(np.array([-np.inf,-np.inf]),.56),([],set()))
    def test_metrics(self):
        r=bench.metrics([({0,2},[0,1,2],{0,1}),(set(),[0,1,2],{1}),({2},[],set())],3)
        self.assertEqual((r['tp'],r['fp'],r['fn'],r['known'],r['false_accepted_unknown']),(1,2,2,2,1))
        self.assertEqual(r['rank']['at3'],dict(known_any_hit=1,recovered_gold_labels=2))
        self.assertEqual(r['accepted_exact'],0)
        self.assertEqual(r['micro_f1'],1/3)
    def test_published_aggregates(self):
        q=bench.load(bench.HERE/'results.json')
        self.assertEqual(set(q),{'versions','models','paired_top1','script_counts'})
        self.assertEqual(sum(q['script_counts'].values()),30)
        for m,by in q['models'].items():
            for name,r in by.items():
                n={'all':30,'reference_certain':24}[name]
                self.assertEqual(n,r['known']+r['unknown']);self.assertEqual(n,r['accepted']+r['abstained'])
                self.assertEqual(r['n_gold_labels'],r['tp']+r['fn'])
                self.assertEqual(r['accepted'],r['false_accepted_unknown']+r['known_accepted'])
                w=q['paired_top1'][name]
                self.assertEqual(w['both_right']+w[m+'_only'],r['rank']['at1']['known_any_hit'])
                self.assertEqual(sum(w.values()),r['known'])
                self.assertLessEqual(r['rank']['at1']['known_any_hit'],r['rank']['at3']['known_any_hit'])
                self.assertLessEqual(r['rank']['at3']['known_any_hit'],r['rank']['at5']['known_any_hit'])
if __name__=='__main__':unittest.main()
