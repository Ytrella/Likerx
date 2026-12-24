"""Deterministic synthetic adapter only; NOT a user's library or evidence of TikTok API availability."""
import json
from pathlib import Path
from reconcile import scope,pack,roll,sha,ZERO,PAGE
S=scope("fixture","owner_a","likes")
def ident(i):return str(9007199254740993+i)
def present(i,date=None):
    row={"id":ident(i),"op":"present"}
    if date is not None:row["date"]=date
    return row
def snapshot(factory,seq=1,*,sc=None,rev=None,region="global",filter="unfiltered",mode="complete",base=None,lease=2_000_000_000,size=PAGE):
    sc=sc or S;rev=rev or f"fixture-r{seq}"
    def pages():
        from itertools import islice
        it=iter(factory());rows=list(islice(it,size));n=0
        while True:
            ahead=list(islice(it,size))
            yield {"scope":sc,"rev":rev,"region":region,"filter":filter,"cursor":f"p{n}" if n else "",
                   "next":f"p{n+1}" if ahead else None,"rows":rows}
            if not ahead:return
            rows=ahead;n+=1
    chain=ZERO;count=0
    for p in pages():
        chain=roll(chain,sha(p));count+=len(p["rows"])
    return ({"scope":sc,"rev":rev,"seq":seq,"base":base,"mode":mode,"region":region,"filter":filter,"rows":count,"chain":chain,"lease":lease},pages)
def write_demo(folder,now):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=False)
    timeline=[snapshot(lambda:(present(i) for i in range(10)),lease=now+3600),
              snapshot(lambda:iter([present(11)]),2,region="region_b",lease=now+3600),
              snapshot(lambda:(present(i) for i in (*range(1,10),11)),3,lease=now+3600)]
    # Only explicit fixture administrative decision pins r1 and r3; never auto-pin unknown inputs.
    (folder/"fixture-grant.json").write_text(pack({"scope":S,"permission_ref":"demo-only","deadline":now+86400,"pins":[sha(timeline[i][0]) for i in (0,2)]})+"\n")
    for m,pages in timeline:
        with (folder/(m["rev"]+".ndjson")).open("w") as f:
            print(pack(m),file=f)
            for p in pages():print(pack(p),file=f)
if __name__=="__main__":
    import argparse,time
    p=argparse.ArgumentParser();p.add_argument("output",type=Path);args=p.parse_args()
    write_demo(args.output,int(time.time()))
