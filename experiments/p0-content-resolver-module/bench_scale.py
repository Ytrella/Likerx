"""Isolated synthetic fixtures only. No real post IDs, accounts, captions, assets or Internet."""
import json,os,platform,sqlite3,sys,tempfile,time
from collections import Counter
from pathlib import Path
from resolver import Resolver,Policy,JsonlSource,FIELDS,pack

def run(n):
    with tempfile.TemporaryDirectory(prefix='resolver-fixture-') as tmp:
        root=Path(tmp)
        # Deliberately artificial, with leading zero and an oversized-for-publication-ID length.
        keys=['0'+str(i).zfill(25) for i in range(n)]
        tags=['local_a','local_b']
        path=root/'cache'; policies=[];adapters=[]
        for source in tags:
            local=[]
            for i,k in enumerate(keys):
                if source=='local_a' and i%5 in (0,1,2):
                    row={'id':k,'caption':'fictional fixture','title':None}
                    if i%5==0:row['author']='test only'
                    local.append(row)
                    if i%10==0:local.append(dict(row)) # benign duplicate
                if source=='local_b' and i%5 in (0,3):
                    local.append({'id':k,'title':'synthetic source title','thumbnail_ref':None})
            f=root/(source+'.jsonl');f.write_text('\n'.join(map(pack,local)))
            p=Policy(source,'internal-fixture-only','authored-synthetic','private_local_metadata',FIELDS,300,30,0,10000,len(policies))
            policies.append(p);adapters.append(JsonlSource(f,p,now=100))
        def open_resolver():
            r=Resolver(path)
            for p,a in zip(policies,adapters):r.bind(p,a)
            return r
        inp=[(k,'https://www.tiktok.com/video/'+k if i%5==4 else None) for i,k in enumerate(keys)]
        # Measures enqueue + receipts committed + reopen + effective reads, not network throughput.
        t0=time.perf_counter();r=open_resolver();r.enqueue(inp+inp[:n//10],100);stop=n//2
        for s in tags:
            for _ in range(stop):assert r.step(s,100) in ('match','missing')
        checkpoint=r.checkpoint();r.close();r=open_resolver();r.recover_interrupted()
        for s in tags:
            for _ in range(n-stop):assert r.step(s,100) in ('match','missing')
            assert r.step(s,100)=='IDLE'
        views=[r.view(k,101) for k in keys];elapsed=time.perf_counter()-t0
        states=Counter(v['state'] for v in views);covered={f:sum(v['fields'][f] is not None for v in views) for f in FIELDS}
        assert states=={'metadata_partial':n*4//5,'link_only_unknown':n//5}
        assert covered['caption']==3*n//5 and covered['title']==2*n//5 and covered['author']==n//5
        assert all(len(v['receipts'])==2 for v in views)
        for v in views:
            assert all(v['evidence'][k].get('source') in (*tags,'owner_input') for k,t in v['fields'].items() if t is not None)
        warm0=time.perf_counter();r.enqueue(inp,102)
        for s in tags:assert r.step(s,102)=='IDLE'
        for k in keys:r.view(k,102)
        warm=time.perf_counter()-warm0
        assert sum(v['attempts'] for v in r.checkpoint().values())==2*n
        assert all(v['jobs']=={'done':n} for v in r.checkpoint().values())
        r.close()
        return dict(n=n,attempts=2*n,independent_sources=2,synthetic_input_duplicates=n//10,identical_source_duplicates=adapters[0].duplicates,
                    checkpoint_committed_before_restart=sum(x['jobs']['done'] for x in checkpoint.values()),states=dict(states),
                    field_nonnull=covered,cold_seconds=round(elapsed,6),warm_seconds=round(warm,6),warm_new_lookups=0,sqlite_bytes=path.stat().st_size)
if __name__=='__main__':
    out={'type':'synthetic engineering fixtures only; no real posts or source availability inference',
         'python':platform.python_version(),'sqlite':sqlite3.sqlite_version,'arch':platform.machine(),'source_policy':'1 worker, two approved local inputs; zero pacing; fully synced per-item SQLite transactions',
         'scale':[run(n) for n in (10,100,1000)]}
    print(json.dumps(out,indent=2))
