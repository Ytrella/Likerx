import unittest
from benchmark import edits,norm
class MetricTest(unittest.TestCase):
    def test_exact(self):self.assertEqual(edits(norm('Ёж И SKY!'),norm('еж и sky')),0)
    def test_empty(self):self.assertEqual(edits([],['a','b']),2)
    def test_delete_insert(self):self.assertEqual(edits(['one','two'],['two','three']),2)
    def test_substitute(self):self.assertEqual(edits(['один','кот'],['один','кит']),1)
if __name__=='__main__':unittest.main()
