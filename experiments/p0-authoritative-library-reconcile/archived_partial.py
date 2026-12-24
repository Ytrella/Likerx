"""Opt-in, read-only legacy relation probe. Local archive values are observation dates, not liked_at/saved_at.
Print aggregates only. Any working DB is in a private temporary directory and removed on completion.
"""
import argparse,json,tempfile,time
from pathlib import Path
from itertools import islice
from reconcile import Book,scope
from fixtures import snapshot
def run(file):
    counts=[];t=time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="lkr-archived-reconcile-") as folder:
        b=Book(Path(folder)/"probe.db",lambda:100)
        try:
            for q,limit in enumerate((10,100,1000,2475,2475,10),1):
                row={"prefix_rows":limit};change=0;removed=0;persisted=0
                for key,kind in (("like","likes"),("favorite","favorites")):
                    sc=scope("owner_legacy_archive","owner_private",kind);b.install(sc,"explicit-private-probe-only",500)
                    def items():
                        with file.open("rb") as f:
                            for raw in islice(f,limit):
                                if len(raw)>65536:raise ValueError("oversize archived row")
                                val=json.loads(raw)
                                if set(val)!={"id","sources"} or not isinstance(val["sources"],dict):raise ValueError("invalid archived row")
                                if key in val["sources"]:
                                    yield {"id":val["id"],"op":"present","date":{"field":"source_observed_at","raw":val["sources"][key]}}
                    m,ps=snapshot(items,q,sc=sc,mode="partial",region="archive_unknown",filter="archive_prefix",lease=480)
                    r=b.begin(m)
                    for p in ps():b.page(r,p)
                    diff=b.finish(r);change+=diff["added"];removed+=diff["removed"];known=sum(1 for _ in b.resolver_ids(sc))
                    row[kind]={"observed_rows_in_prefix":m["rows"],"new":diff["added"],"last_known_present":known};persisted+=known
                row.update(new_relations=change,removed=removed,last_known_present=persisted);counts.append(row)
            if not ([x["new_relations"] for x in counts]==[10,90,900,1475,0,0] and all(x["removed"]==0 for x in counts)):
                raise ValueError("aggregate expectations mismatch; do not emit success")
            return {"source":"authorized local legacy archive; no network; partial only","distinct_ids_as_provided":2475,
                    "date_semantics":"source_observed_at, timezone unspecified; not an event timestamp","rows":counts,
                    "wall_ms":round((time.perf_counter()-t)*1000,2),"personal_ids_emitted":0}
        finally:b.close()
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--input",type=Path,required=True);v=p.parse_args()
    print(json.dumps(run(v.input),indent=2))
