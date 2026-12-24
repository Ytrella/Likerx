import tempfile, unittest, sys, json, subprocess
from pathlib import Path
import benchmark as b
import numpy as np

class Bench(unittest.TestCase):
    def test_ties(self):
        np.testing.assert_array_equal(b.top(np.array([1,2,2,3,2,0]),3),[3,1,2])
    def test_quant_and_norm(self):
        x=b.queries()
        y,inv=b.quant(x)
        self.assertTrue(np.all(np.isfinite(inv)))
        np.testing.assert_allclose(np.linalg.norm(y*inv[:,None],axis=1),1,atol=1e-6)
        self.assertLess(abs(x[b.K] @ (y[b.K]*inv[b.K])-1),0.001)
    def test_full_small(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'smoke.json'
            subprocess.run([sys.executable,str(b.HERE/'benchmark.py'),'--rows','512','--out',str(p)],check=True)
            x=json.loads(p.read_text())['scales'][0]
            self.assertEqual(x['f32_bytes'],512*384*4)
            self.assertEqual(x['i8_bytes'],512*(384+4))
            self.assertEqual(x['exact_set_checks'],4)
            self.assertGreater(x['runs'][0]['recall_at10'],0.9)
if __name__=='__main__': unittest.main()
