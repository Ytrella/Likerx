import unittest
from benchmark import clean,fixed,apply,override
import numpy as np
class Check(unittest.TestCase):
 def test_fixed(self):
  r=fixed(); self.assertEqual([sum(x['split']==k for x in r) for k in ('prototype','calibration','heldout')],[24,20,48]);self.assertEqual(len({x['text'] for x in r}),len(r))
 def test_url_and_mixed(self):
  self.assertEqual(clean('https://example.invalid/спорт www.example.invalid/Fitness'),'');self.assertEqual(clean('Готовим суп https://example.invalid/спорт'),'Готовим суп');self.assertEqual(clean('123'), '')
 def test_abstain_margin(self):
  self.assertEqual(apply(np.array([.7,.69,.2,.3,.1,.1]),.5,.02),'unknown');self.assertEqual(apply(None,0,0),'unknown')
 def test_human_wins(self):
  self.assertEqual(override('travel','gardening'),'gardening');self.assertEqual(override('software','unknown'),'unknown');self.assertEqual(override('sewing'),'sewing')
if __name__=='__main__':unittest.main()
