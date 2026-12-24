"""Single-process CPU benchmark. Norm. transcripts and true geometry evaluated separately."""
import argparse,json,os,platform,resource,sys,time
from pathlib import Path
import cv2,numpy as np,onnxruntime as ort
from assets import ensure,DEFAULT
from labels import G,IGNORE,NEG,frame
from ocr import Pipeline,ms
from eval_metrics import evaluate,summary
def rss():return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,2) # Linux
def timing(x):
    return {"n":len(x),"p50_ms":round(float(np.percentile(x,50)),2),"p95_ms":round(float(np.percentile(x,95)),2)}
def main(assets,side,reps):
    ensure(assets)
    before=rss();start=time.perf_counter();p=Pipeline(assets,side);load=ms(start);after_load=rss()
    rows={};durations={k:[] for k in ["all","positive","negative","detect","decode_resize"]}
    p.run(frame(assets,"english"))  # warm-up excluded
    for _ in range(reps):
        for name in [*G,*NEG]:
            t=time.perf_counter();im=frame(assets,name);durations["decode_resize"].append(ms(t))
            row=p.run(im)
            durations["positive" if name in G else "negative"].append(row["total_ms"])
            durations["all"].append(row["total_ms"]);durations["detect"].append(row["det_ms"])
            if name not in rows:
                rows[name]={"result":row,"evaluation":evaluate(G.get(name,[]),IGNORE.get(name,[]),row["rows"])}
            else:
                assert row["rows"]==rows[name]["result"]["rows"],name
    res=lambda names:summary([rows[n]["evaluation"] for n in names])
    return {"host":platform.machine(),"python":sys.version.split()[0],"opencv":cv2.__version__,"numpy":np.__version__,"ort":ort.__version__,
            "long_edge":side,"replicates":reps,"ort_cpu_threads":1,"opencv_threads":1,"model_bytes":{n:(assets/n).stat().st_size for n in ["det.onnx","rec.onnx"]},
            "session_create_ms":round(load,2),"process_peak_mib":{"pre_model":before,"loaded":after_load,"end":rss()},
            "timing":{k:timing(v) for k,v in durations.items()},"all":res(rows),"positive":res(G),"new_positive":res(["saransk","kaliningrad"]),
            "blanks":{"n":len(NEG),"raw_regions":sum(len(rows[n]["result"]["rows"]) for n in NEG),
                      "emitting":sum(rows[n]["result"]["status"]=="observed" for n in NEG)},"rows":rows}
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--assets",type=Path,default=DEFAULT);ap.add_argument("--side",type=int,default=960)
    ap.add_argument("--reps",type=int,default=3);args=ap.parse_args()
    if args.reps<1:ap.error("positive reps required")
    print(json.dumps(main(args.assets,args.side,args.reps),ensure_ascii=False,indent=2))
