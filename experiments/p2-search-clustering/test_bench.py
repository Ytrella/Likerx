import unittest
import numpy as np
from bench import prepare,choose,metrics,TS,C,L
class Checks(unittest.TestCase):
 def test_pairs(self):
  self.assertEqual(len(C['pairs']),12);self.assertEqual(len({x for r in C['pairs'] for x in r[2:]}),72)
 def test_url_no_scores(self):
  z=prepare(np.full((1,8),-2.),np.zeros((1,8),bool),['url']);self.assertTrue(not z['active'].any())
 def test_risk_budget(self):
  sc=np.zeros((4,8));sc[:,0]=[.95,.9,.8,.3];y=np.zeros((4,8),bool);y[:2,0]=True;z=prepare(sc,y,['known','known','near','far']);i=choose(z,np.arange(4),True);r=metrics(z,i);self.assertEqual(r['tp'],2);self.assertEqual(r['fp'],0);self.assertGreater(TS[i],.8)
if __name__=='__main__':unittest.main()
