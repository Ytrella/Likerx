"""Small offline DB detection + perspective crop + eslav CTC recognition probe. All frames BGR uint8."""
import math,time
import cv2,numpy as np,onnxruntime as ort,pyclipper,yaml
cv2.setNumThreads(1)
def ms(t):return (time.perf_counter()-t)*1000
def pts_order(pts):
    pts=np.array(pts,np.float32)
    center=pts.mean(axis=0)
    pts=pts[np.argsort(np.arctan2(pts[:,1]-center[1],pts[:,0]-center[0]))]
    return np.roll(pts,-int(np.argmin(pts.sum(axis=1))),axis=0)
def rectify(frame,box):
    box=pts_order(box);a,b,c,d=box
    w=max(2,round(max(np.linalg.norm(b-a),np.linalg.norm(c-d))))
    h=max(2,round(max(np.linalg.norm(d-a),np.linalg.norm(c-b))))
    mat=cv2.getPerspectiveTransform(box,np.float32([[0,0],[w-1,0],[w-1,h-1],[0,h-1]]))
    roi=cv2.warpPerspective(frame,mat,(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    return np.rot90(roi).copy() if h>1.5*w else roi
def session(p):
    cfg=ort.SessionOptions();cfg.intra_op_num_threads=1;cfg.inter_op_num_threads=1;cfg.log_severity_level=3
    return ort.InferenceSession(str(p),sess_options=cfg,providers=["CPUExecutionProvider"])
def contour_score(prob,points):
    x,y,w,h=cv2.boundingRect(points.astype(np.int32))
    mask=np.zeros((h,w),np.uint8)
    cv2.fillPoly(mask,[(points-[x,y]).astype(np.int32)],1)
    return float(cv2.mean(prob[y:y+h,x:x+w],mask)[0])
class Pipeline:
    def __init__(self,assets,side=960):
        if not (64<=side<=1600):raise ValueError("side outside benchmark budget")
        self.side=side
        self.det=session(assets/"det.onnx");self.rec=session(assets/"rec.onnx")
        self.post=yaml.safe_load((assets/"det.yml").read_text())["PostProcess"]
        cfg=yaml.safe_load((assets/"rec.yml").read_text())
        self.abc=[""]+cfg["PostProcess"]["character_dict"]+[" "]
    def detect(self,frame):
        h,w=frame.shape[:2];z=self.side/max(h,w)
        dh,dw=[max(32,32*round(x*z/32)) for x in (h,w)]
        a=cv2.resize(frame,(dw,dh)).astype(np.float32)/255
        a-=np.float32([.485,.456,.406]);a/=np.float32([.229,.224,.225])
        prob=self.det.run(None,{self.det.get_inputs()[0].name:a.transpose(2,0,1)[None,...]})[0][0,0]
        ph,pw=prob.shape
        mask=(prob>self.post["thresh"]).astype(np.uint8)
        contours,_=cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
        result=[]
        for c in sorted(contours,key=cv2.contourArea,reverse=True)[:self.post["max_candidates"]]:
            rect=cv2.minAreaRect(c)
            if min(rect[1])<3:continue
            hull=cv2.boxPoints(rect)
            hull[:,0]=np.clip(hull[:,0],0,pw-1);hull[:,1]=np.clip(hull[:,1],0,ph-1)
            score=contour_score(prob,hull)
            if score<self.post["box_thresh"]:continue
            perimeter=cv2.arcLength(hull,True)
            if perimeter<1:continue
            expand=cv2.contourArea(hull)*self.post["unclip_ratio"]/perimeter
            off=pyclipper.PyclipperOffset()
            ip=np.rint(hull*16).astype(np.int64)
            if abs(pyclipper.Area(ip.tolist()))<1:continue
            off.AddPath(ip.tolist(),pyclipper.JT_ROUND,pyclipper.ET_CLOSEDPOLYGON)
            paths=off.Execute(expand*16)
            if len(paths)!=1:continue
            rect=cv2.minAreaRect(np.asarray(paths[0],np.float32)/16)
            if min(rect[1])<5:continue
            box=cv2.boxPoints(rect);box*=np.float32([w/pw,h/ph])
            box[:,0]=np.clip(box[:,0],0,w-1);box[:,1]=np.clip(box[:,1],0,h-1)
            result.append((pts_order(box),score))
        return sorted(result,key=lambda r:-r[1])
    def recognize(self,roi):
        w=min(320,max(1,math.ceil(48*roi.shape[1]/roi.shape[0])))
        a=cv2.resize(roi,(w,48)).astype(np.float32)
        x=np.zeros((1,3,48,320),np.float32)
        x[0,:,:,:w]=(a/127.5-1).transpose(2,0,1)
        y=self.rec.run(None,{self.rec.get_inputs()[0].name:x})[0][0]
        if y.shape[-1]!=len(self.abc):raise ValueError("wrong recognizer/dictionary pair")
        ids=y.argmax(axis=1);keep=[i for i,k in enumerate(ids) if k and (i==0 or k!=ids[i-1])]
        return "".join(self.abc[ids[i]] for i in keep),float(np.mean([y[i,ids[i]] for i in keep])) if keep else 0.
    def run(self,frame):
        t=time.perf_counter();boxes=self.detect(frame);d_ms=ms(t);rows=[]
        for idx,(box,score) in enumerate(boxes):
            s,conf=self.recognize(rectify(frame,box)) if idx<48 else ("",0.)
            accepted=conf>=.65 and sum(x.isalnum() for x in s)>=2
            rows.append(dict(box=box.round(2).tolist(),det_conf=round(score,5),text=s,rec_conf=round(conf,5),accepted=bool(accepted)))
        return {"status":"observed" if any(r["accepted"] for r in rows) else "no_accepted_text",
                "rows":rows,"recognition_budget_skipped":max(0,len(boxes)-48),"det_ms":d_ms,"total_ms":ms(t)}
