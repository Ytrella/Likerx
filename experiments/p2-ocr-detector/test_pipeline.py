import os,unittest,tempfile
from pathlib import Path
import cv2,numpy as np
from assets import verify
from labels import G,IGNORE,frame,q
from eval_metrics import norm,edit,iou,evaluate,summary
from ocr import rectify,Pipeline
from select_frames import Selector
class Core(unittest.TestCase):
    def test_retrieval_ignores_line_splits_not_script(self):
        from retrieval import measure
        data={"sample":{"evaluation":{"transcripts":[{"reference":"FIRE EXIT МОСКВА"}]},"result":{"rows":[{"accepted":True,"text":v} for v in ("EXIT","FIRE","MOCKBA")]}}}
        x=measure(data);self.assertEqual((x["tp"],x["fp"],x["fn"]),(2,1,1))
    def test_hash_rejects_mismatch(self):
        with tempfile.TemporaryDirectory() as loc:
            path=Path(loc)/"rec.yml";path.write_bytes(b"a")
            with self.assertRaises(ValueError):verify(path,path.name)
    def test_labels_are_convex(self):
        for name,rows in G.items():
            for poly in [r[2] for r in rows]+IGNORE.get(name,[]):
                self.assertTrue(cv2.isContourConvex(poly),name)
    def test_unicode_no_confusable_fold(self):
        self.assertNotEqual(norm("МОСКВА"),norm("MOCKBA"))
        self.assertEqual(norm(" А-я. 5"),"ая5");self.assertEqual(edit("два","да"),1)
    def test_iou_rotation_and_symmetry(self):
        a=q(0,0,10,10);b=q(5,0,15,10)
        self.assertAlmostEqual(iou(a,b),1/3);self.assertEqual(iou(a,b),iou(b,a))
    def test_one_to_one_and_insertions(self):
        a=q(0,0,10,10);b=q(80,0,90,10)
        pred=dict(box=a,text="abc",accepted=True)
        rs=evaluate([("abc","latin",a),("z","latin",b)],[],[pred,pred])
        out=summary([rs])
        self.assertEqual((out["tp"],out["fp"],out["fn"]),(1,1,1))
        self.assertEqual(out["e2e_layout_cer"],1.) # z deleted; duplicate abc inserted
    def test_reject_is_deletion_and_not_false_text(self):
        a=q(0,0,10,10);b=q(80,0,90,10)
        rs=evaluate([("abc","latin",a)],[b],[dict(box=a,text="abc",accepted=False),dict(box=b,text="junk",accepted=True)])
        self.assertEqual((rs["ignored_boxes"],rs["fp"]),(1,0));self.assertEqual(rs["transcripts"][0]["errors"],3)
    def test_blank_shapes(self):
        self.assertEqual(evaluate([],[],[])["tp"],0)
        self.assertTrue(rectify(np.zeros((40,60,3),np.uint8),q(10,1,20,39)).shape[1]>20)
    def test_temporal_heartbeat(self):
        s=Selector();im=np.zeros((180,320,3),np.uint8)
        reasons=[s.step(im,k) for k in range(15)];self.assertEqual([(i,x) for i,x in enumerate(reasons) if x],[(0,"first"),(12,"heartbeat")])
    def test_small_change_and_disappearance(self):
        s=Selector();im=np.full((120,180,3),120,np.uint8);new=im.copy()
        cv2.putText(new,"a",(54,75),cv2.FONT_HERSHEY_SIMPLEX,.5,(255,255,255),1)
        self.assertTrue(s.step(im,0));self.assertTrue(s.step(new,1));self.assertTrue(s.step(im,2))
@unittest.skipUnless(os.environ.get("OCR_ASSETS"),"set OCR_ASSETS for model checks")
class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from assets import ensure
        cls.a=Path(os.environ['OCR_ASSETS']);ensure(cls.a);cls.p=Pipeline(cls.a)
    def test_full_frame_cyrillic(self):
        r=self.p.run(frame(self.a,"exit"));self.assertTrue(any(x["accepted"] and x["text"]=="ВЫХОД" for x in r["rows"]))
    def test_full_frame_latin(self):
        r=self.p.run(frame(self.a,"english"));self.assertTrue(any(x["accepted"] and x["text"]=="FIRE EXIT" for x in r["rows"]))
    def test_abstain(self):
        self.assertEqual(self.p.run(frame(self.a,"grass"))["status"],"no_accepted_text")
if __name__=="__main__":unittest.main()
