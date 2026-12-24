"""Approved exact-ID local metadata experiment. Output aggregates only; no URLs fetched."""
import argparse,json,os,sys,tempfile,time
from pathlib import Path
from collections import Counter
from resolver import Policy,Resolver,JsonlSource,FIELDS,exact

def run(source,requests,policyfile,dbpath,first_n=None):
    now=lambda:int(time.time())
    config=json.loads(Path(policyfile).read_text());config['allowed']=tuple(config['allowed']);p=Policy(**config);p.check()
    if p.not_after<=now():raise ValueError('approval expired')
    # Manifest states external authority, does not itself confer rights.
    a=JsonlSource(source,p);r=Resolver(dbpath)
    try:
        r.bind(p,a);inputs=[]
        with Path(requests).open() as f:
            for i,line in enumerate(f):
                if first_n is not None and i>=first_n:break
                entry=json.loads(line)
                if not isinstance(entry,dict) or not set(entry)<= {'id','canonical_url'}:raise ValueError('request shape')
                inputs.append((exact(entry['id']),entry.get('canonical_url')))
        r.enqueue(inputs,now());before=r.checkpoint()[p.source]['attempts'];stop=None
        while True:
            res=r.step(p.source,now(),finish_clock=now)
            if res in ('match','missing','conflict'):continue
            stop=res;break    # never loop on a wait, denial or source error
        counts=Counter();nonnull=Counter({f:0 for f in FIELDS});proved=Counter({f:0 for f in FIELDS});receipts=Counter();stale=0
        ids=list(dict.fromkeys(k for k,_ in inputs))
        for k in ids:
            v=r.view(k,now());counts[v['state']]+=1;stale+=v['expired_receipts']
            for rec in v['receipts']:receipts[rec['status']]+=1
            for f,val in v['fields'].items():
                if val is not None:
                    nonnull[f]+=1
                    if v['evidence'][f]['source']==p.source:proved[f]+=1
        after=r.checkpoint()[p.source]
        return dict(requested=len(inputs),unique_ids=len(ids),new_source_lookups=after['attempts']-before,
            field_nonnull=nonnull,field_proven_from_bound_source=proved,states=counts,
            fresh_receipts=receipts,expired_receipts=stale,checkpoint=after,stop=stop,
            duplicate_source_rows=a.duplicates,conflicting_source_ids=a.conflicts)
    finally:r.close()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('source','requests','policy'):p.add_argument('--'+n,required=True,type=Path)
    p.add_argument('--private-db',type=Path,help='optional; private directory with mode 0700 required, plaintext SQLite')
    a=p.parse_args();os.umask(0o077)
    try:
        with tempfile.TemporaryDirectory(prefix='resolver-private-') as tmp:
            if a.private_db is None and json.loads(a.policy.read_text()).get('interval')!=0:raise ValueError('durable DB required for pacing')
            path=a.private_db or Path(tmp)/'cache.sqlite'
            if path.parent.stat().st_mode&0o077 or path.is_symlink() or (path.exists() and path.stat().st_mode&0o077):raise ValueError('private mode required')
            print(json.dumps(run(a.source,a.requests,a.policy,path),indent=2,sort_keys=True))
    except (ValueError,KeyError,TypeError,OSError) as exc:
        # Avoid raw row fragments or source paths in output/error; fail nonzero.
        print('invalid or inaccessible private inputs/policy; no aggregate produced',file=sys.stderr);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
