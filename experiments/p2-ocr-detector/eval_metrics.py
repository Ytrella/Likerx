"""Line-level geometry-aware metrics; no GT fed to inference. Unmatched transcript cost is explicit."""
import unicodedata
import cv2,numpy as np
from scipy.optimize import linear_sum_assignment
def norm(s):return "".join(c for c in unicodedata.normalize("NFC",s).casefold() if c.isalnum())
def edit(a,b):
    v=list(range(len(b)+1))
    for i,c in enumerate(a,1):
        w=[i]
        for j,d in enumerate(b,1):w.append(min(v[j]+1,w[-1]+1,v[j-1]+int(c!=d)))
        v=w
    return v[-1]
def area(q):return abs(cv2.contourArea(np.float32(q)))
def inter(a,b):
    a=cv2.convexHull(np.float32(a));b=cv2.convexHull(np.float32(b))
    return max(0.,cv2.intersectConvexConvex(a,b)[0])
def iou(a,b):
    iv=inter(a,b)
    return iv/max(1e-8,area(a)+area(b)-iv)
def evaluate(gt,ign,preds,thr=.5):
    m=np.array([[iou(g[2],r["box"]) for r in preds] for g in gt],float).reshape(len(gt),len(preds))
    pairs={}
    if m.size:
        # maximize cardinality above threshold first, then IoU
        quality=np.where(m>=thr,m+1+min(m.shape),0.)
        rows,cols=linear_sum_assignment(quality,maximize=True)
        pairs={int(i):int(j) for i,j in zip(rows,cols) if m[i,j]>=thr}
    missed_pred=[i for i,r in enumerate(preds) if i not in pairs.values()]
    ignored=[i for i in missed_pred if any(inter(preds[i]["box"],p)>.5*area(preds[i]["box"]) for p in ign)]
    unmatched=[i for i in missed_pred if i not in ignored]
    in_text=[]
    for i,(s,lang,q) in enumerate(gt):
        if s is None:continue
        j=pairs.get(i);pred=preds[j] if j is not None else None
        txt=norm(pred["text"]) if pred and pred["accepted"] else ""
        in_text.append({"reference":s,"script":lang,"prediction":pred["text"] if pred and pred["accepted"] else "",
                        "matched":j is not None,"iou":round(m[i,j],3) if j is not None else None,
                        "chars":len(norm(s)),"errors":edit(norm(s),txt)})
    return {"tp":len(pairs),"fp":len(unmatched),"fn":len(gt)-len(pairs),"ignored_boxes":len(ignored),
            "unmatched_accepted":[preds[j]["text"] for j in unmatched if preds[j]["accepted"]],
            "detection_only_accepted":[preds[j]["text"] for i,j in pairs.items() if gt[i][0] is None and preds[j]["accepted"]],
            "transcripts":in_text}
def summary(rows):
    a={k:sum(r[k] for r in rows) for k in ("tp","fp","fn","ignored_boxes")}
    ts=[t for r in rows for t in r["transcripts"]]
    ins=sum(len(norm(s)) for r in rows for s in r["unmatched_accepted"])
    err=sum(t["errors"] for t in ts);chars=sum(t["chars"] for t in ts)
    def div(x,y):return round(x/y,5) if y else None
    a.update(precision=div(a["tp"],a["tp"]+a["fp"]),recall=div(a["tp"],a["tp"]+a["fn"]),
             exact=sum(t["errors"]==0 for t in ts),targets=len(ts),edit_errors_in_targets=err,unmatched_insertions=ins,ref_chars=chars,
             e2e_layout_cer=div(err+ins,chars),matched_only_cer=div(sum(t["errors"] for t in ts if t["matched"]),sum(t["chars"] for t in ts if t["matched"])),
             detection_only_accepted=sum(len(r["detection_only_accepted"]) for r in rows))
    return a
