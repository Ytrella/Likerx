"""Frame selector + a controlled, still-derived counterfactual. No video, network, or audio."""
import argparse,json,time
from pathlib import Path
import cv2,numpy as np
from assets import ensure,DEFAULT
from labels import frame
from ocr import Pipeline,ms
from eval_metrics import norm
from bench import timing
class Selector:
    def __init__(self):self.prev=None;self.last=None
    def step(self,im,k):
        cur=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY);prev=self.prev;self.prev=cur
        if prev is None or cur.shape!=prev.shape:self.last=k;return "first"
        # Whole-frame average can lose a one-digit change. Register small camera translations;
        # use 24x24 overlapping windows (12px stride) at full input res; exclude 7px warped border.
        def small(a):return cv2.resize(a,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA).astype(np.float32)
        (dx,dy),score=cv2.phaseCorrelate(small(prev),small(cur));dx*=2;dy*=2
        reason=None
        if score>.18 and (abs(dx)>4 or abs(dy)>4):reason="motion"
        if score>.18 and abs(dx)<=4 and abs(dy)<=4:
            # Rounded pixel translation avoids resampling noise on static frames.
            prev=cv2.warpAffine(prev,np.float32([[1,0,round(dx)],[0,1,round(dy)]]),(cur.shape[1],cur.shape[0]),borderMode=cv2.BORDER_REPLICATE)
        delta=cur.astype(np.int16)-prev.astype(np.int16)
        delta-=int(np.median(delta[::8,::8]))
        diff=np.abs(delta[7:-7,7:-7])
        if min(diff.shape)>=24:
            count=cv2.boxFilter((diff>=30).astype(np.float32),-1,(24,24),normalize=False)
            mean=cv2.boxFilter(np.minimum(diff,127).astype(np.float32),-1,(24,24))
            if np.any((count[12:-11:12,12:-11:12]>=13)&(mean[12:-11:12,12:-11:12]>=2.7)):reason=reason or "tile"
        if reason is None and k-self.last>=12:reason="heartbeat"
        if reason is not None:self.last=k
        return reason
def state(k):
    if k==6:return ("A2",.57,(31,67))
    if k==7:return ("A3",.57,(31,67))
    if 14<=k<=15:return ("OK",.48,(411,243))
    if k==22:return ("17",.36,(302,185))
    if 29<=k<=31:return ("R1",.64,(466,301))
    if k==32:return ("R7",.64,(466,301))
    return ("",0,(0,0))
def frames(assets,src):
    bg=cv2.resize(frame(assets,src),(640,360),interpolation=cv2.INTER_AREA);h,w=bg.shape[:2]
    gen=np.random.default_rng(4260)
    for k in range(40):
        dx=[0,1,0,-1][k%4];dy=[0,-1,0,1][k%4]
        im=cv2.warpAffine(bg,np.float32([[1,0,dx],[0,1,dy]]),(w,h),borderMode=cv2.BORDER_REFLECT)
        im=np.clip(im.astype(np.int16)+[0,4,-3,2][k%4]+gen.integers(-2,3,(h,w,1),dtype=np.int16),0,255).astype(np.uint8)
        text,scale,xy=state(k)
        if text:
            cv2.putText(im,text,xy,cv2.FONT_HERSHEY_SIMPLEX,scale,(0,0,0),3,cv2.LINE_AA)
            cv2.putText(im,text,xy,cv2.FONT_HERSHEY_SIMPLEX,scale,(255,255,255),1,cv2.LINE_AA)
        if k==35:cv2.rectangle(im,(111,222),(150,240),(0,128,255),-1)
        if k==38:im[100,100]=255  # non-text subpixel-scale nuisance
        yield im,text
def dh(gray):
    g=cv2.resize(gray,(9,8),interpolation=cv2.INTER_AREA)
    return g[:,1:]>g[:,:-1]
def evaluate_seq(assets,src,p):
    sel=Selector();obs=[];old=[];periodic=[];tim=[];ev=[];prev="";prevgray=None;prevhash=None
    for i,(im,truth) in enumerate(frames(assets,src)):
        if truth!=prev:ev.append(i)
        prev=truth
        if i%5==0:periodic.append(i)
        gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY);h=dh(gray)
        if prevgray is None or np.sum(h!=prevhash)>=4 or np.mean(cv2.absdiff(gray[240:],prevgray[240:]))>=2:old.append(i)
        prevhash,prevgray=h,gray
        t=time.perf_counter();why=sel.step(im,i);tim.append(ms(t))
        if why:
            pred=p.run(im);texts=[r["text"] for r in pred["rows"] if r["accepted"]]
            obs.append(dict(i=i,why=why,truth=truth,texts=texts,status=pred["status"],ocr_ms=round(pred["total_ms"],2)))
    selected=[r["i"] for r in obs]
    targets=[e for e in ev if state(e)[0]];blanks=[r for r in obs if not r["truth"]]
    # Separate immediate onset/offset from coverage during the visible span.
    spans=[];start=None;prior=""
    for k in range(41):
        truth=state(k)[0] if k<40 else ""
        if truth!=prior:
            if prior:spans.append((start,k))
            start=k if truth else None
        prior=truth
    def coverage(indices):return sum(any(a<=i<b for i in indices) for a,b in spans)
    phases=[{"phase":phase,"immediate":len(set(range(phase,40,5))&set(ev)),"visible_states":coverage(range(phase,40,5))} for phase in range(5)]
    return {"frames":40,"visible_tokens":len(spans),"fixed_phase_sensitivity":phases,"tile_visible_tokens":coverage(selected),"truth_transitions":ev,"entry_or_replace":targets,"fixed_every_5":{"selected":periodic,"events_hit":len(set(periodic)&set(ev))},
        "dhash_or_lower_mae_baseline":{"selected":old,"events_hit":len(set(old)&set(ev))},
        "tile":{"selected":selected,"events_hit":len(set(selected)&set(ev)),"n_non_event_selected":len(set(selected)-set(ev)),
                "entry_or_replace_exact":sum(any(norm(s)==norm(r["truth"]) for s in r["texts"]) for r in obs if r["i"] in targets),
                "blank_selected":len(blanks),"blank_emitting":sum(bool(r["texts"]) for r in blanks),
                "selector_timing":timing(tim),"ocr_timing":timing([r["ocr_ms"] for r in obs]),"observations":obs}}
def low_contrast(assets,p):
    # Independent negative-control excursion: guaranteed low contrast, one frame, frozen background.
    im=cv2.resize(frame(assets,"sky"),(640,360))
    mask=np.zeros(im.shape[:2],np.uint8)
    cv2.putText(mask,"B4",(211,185),cv2.FONT_HERSHEY_SIMPLEX,.45,16,1,cv2.LINE_AA)
    changed=np.minimum(255,im.astype(np.uint16)+mask[...,None]).astype(np.uint8)
    y,x=np.nonzero(mask);sel=Selector()
    picks=[sel.step(f,k) for k,f in enumerate((im,changed,im))]
    force=p.run(changed)
    return dict(contrast_cap=int(mask.max()),bbox=[int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)],reason_per_frame=picks,
                forced_ocr=[r["text"] for r in force["rows"] if r["accepted"]])
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--assets",type=Path,default=DEFAULT);args=ap.parse_args();ensure(args.assets)
    p=Pipeline(args.assets);ans={n:evaluate_seq(args.assets,n,p) for n in ["sky","grass"]};ans["low_contrast_control"]=low_contrast(args.assets,p);print(json.dumps(ans,ensure_ascii=False,indent=2))
