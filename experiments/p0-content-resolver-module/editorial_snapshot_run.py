"""Local positive-control + independent-control comparison. Only approved public metadata is processed."""
import argparse,json,os,tempfile,time
from pathlib import Path
from run_local import run
from resolver import pack
def audit(src,positive,independent):
    os.umask(0o077);out={}
    with tempfile.TemporaryDirectory(prefix='reviewed-catalog-') as d:
        base=Path(d);p=base/'policy.json'
        p.write_text(pack(dict(source='pt_editorial_index',permission='reviewed-pt-wikipedia-revision-71439526',
            license='CC BY-SA 4.0 editorial text only; attribution to page contributors; no license for linked posts',
            scope='private_local_metadata',allowed=['editorial_context','author','canonical_url'],ttl=300,miss_ttl=120,interval=0,
            not_after=int(time.time())+600,priority=0)))
        for name,requests in [('source_positive',positive),('external_control',independent)]:
            db=base/(name+'.sqlite');x=run(src,requests,p,db);y=run(src,requests,p,db)
            assert x['unique_ids']==x['requested']==x['new_source_lookups']==10 and y['new_source_lookups']==0
            assert x['field_proven_from_bound_source']['caption']==0 and x['stop']=='IDLE'
            out[name]=dict(n=x['unique_ids'],fresh_receipts=x['fresh_receipts'],states=x['states'],
                    nonnull_from_editorial_source=x['field_proven_from_bound_source'],cold_lookups=x['new_source_lookups'],
                    warm_lookups=y['new_source_lookups'],conflicting_source_ids=x['conflicting_source_ids'])
    return {'source_type':'published editorial catalog; NOT original captions; NO TikTok requests or media',
            'source_revision':'71439526','evaluations':out}
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('source','positive','independent'):p.add_argument('--'+name,required=True,type=Path)
    a=p.parse_args();print(json.dumps(audit(a.source,a.positive,a.independent),indent=2,sort_keys=True))
