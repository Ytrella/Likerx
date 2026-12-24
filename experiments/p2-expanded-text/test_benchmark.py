import unittest
import numpy as np
from benchmark import clean,setpred,stats,searchitems,retr,fit
from dataset import A,LABELS
class Checks(unittest.TestCase):
 def test_no_url(self): self.assertFalse(clean('www.example.invalid/transport https://example.invalid/пища'));self.assertEqual(clean('тепло https://example.invalid/foo'),'тепло')
 def test_multilabel(self):
  s=np.array([[.9,.8,.79],[-2,-2,-2],[.8,.6,.7]]);p=setpred(s,.72,.15);np.testing.assert_array_equal(p,[[1,1,0],[0,0,0],[1,0,0]])
 def test_metrics(self):
  y=np.array([[1,1],[0,0]],bool);p=np.array([[1,0],[1,0]],bool);x=stats(y,p);self.assertEqual((x['tp'],x['fp'],x['fn'],x['false_accept_empty']),(1,1,1,1));self.assertEqual(x['micro_f1'],.5)
 def test_retrieval_metric(self):
  docs,qs=searchitems();s=np.array([[q['rel'].get(d[0],0) for d in docs] for q in qs]);self.assertAlmostEqual(retr(s)['all']['ndcg5'],1);self.assertEqual(retr(s)['all']['recall5'],1);self.assertEqual(len(docs),54)
if __name__=='__main__':unittest.main()
