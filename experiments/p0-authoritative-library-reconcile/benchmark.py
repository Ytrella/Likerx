"""Bounded synthetic benchmark. Independent process and temporary SQLite per size."""
import argparse,json,os,platform,resource,sqlite3,subprocess,sys,tempfile,time
from pathlib import Path
from reconcile import Book,PAGE,sha
from fixtures import S,ident,present,snapshot
def worker(n):
    with tempfile.TemporaryDirectory(prefix="lkr-snap-bench-") as tmp:
        path=Path(tmp)/"run.db";b=Book(path,lambda:100);d={};initial_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024
        def run(label,nfn,seq,trust=True,**kwargs):
            start=time.perf_counter();m,pg=snapshot(nfn,seq,**kwargs)
            b.install(S,"demo-private-fixture",2000,[sha(m)] if trust else ())
            r=b.begin(m);max_page=0;count=0;st=time.perf_counter()
            for p in pg():
                b.page(r,p);count+=1;max_page=max(max_page,len(p["rows"]))
            out=b.finish(r);done=time.perf_counter()
            d[label]={"rows":m["rows"],"pages":count,"max_page_rows":max_page,**out,
                      "ingest_commit_ms":round(1000*(done-st),2),"prepare_and_apply_ms":round(1000*(done-start),2)}
        try:
            run("initial",lambda:(present(i) for i in range(n)),1)
            run("regional",lambda:iter([present(n)]),2,region="region_b")  # pinned 'complete', deliberately non-global -> partial
            run("regional_repeat",lambda:iter([present(n)]),3,region="region_b")
            assert b.view(S,ident(0))["current"]=="unknown" and b.view(S,ident(0))["last_known"]=="present"
            def fresh():
                for i in range(n):
                    if i%10:yield present(i)
                yield present(n);yield present(n+1)
            run("authoritative",fresh,4)
            run("explicit_tombstone",lambda:iter([{"id":ident(n),"op":"removed"}]),5,mode="delta",base="fixture-r4")
            minus=(n+9)//10;active=sum(1 for _ in b.resolver_ids(S))
            assert d["initial"]["added"]==n and d["regional"]["removed"]==0 and d["regional"]["added"]==1
            assert d["regional_repeat"]["added"]==d["regional_repeat"]["removed"]==0
            assert d["authoritative"]["removed"]==minus and d["authoritative"]["added"]==1 and d["explicit_tombstone"]["removed"]==1 and active==n-minus+1
            return dict(n=n,final_present=active,rows_staged_at_end=b.db.execute("SELECT count(*) FROM stage").fetchone()[0],
                peak_process_mib=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,2),pre_work_peak_process_mib=initial_rss,
                sqlite_bytes=path.stat().st_size,phases=d)
        finally:b.close()
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--one",type=int);args=p.parse_args()
    if args.one:print(json.dumps(worker(args.one)));raise SystemExit
    sizes=[10,100,1000,25000,50000]
    vals=[json.loads(subprocess.check_output([sys.executable,__file__,"--one",str(n)])) for n in sizes]
    print(json.dumps(dict(type="synthetic only, not live provider data",python=platform.python_version(),sqlite=sqlite3.sqlite_version,architecture=platform.machine(),page_cap=PAGE,runs=vals),indent=2))
