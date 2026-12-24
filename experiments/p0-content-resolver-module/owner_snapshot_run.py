"""One-time authorized local snapshot smoke. No identifiers, values or private receipts in output."""
import argparse,json,os,time,tempfile
from pathlib import Path
from run_local import run
from resolver import pack
def test(source,requests):
    os.umask(0o077);out=[]
    with tempfile.TemporaryDirectory(prefix='owner-resolver-private-') as d:
        root=Path(d);p=root/'policy.json'
        p.write_text(pack(dict(source='owner_stored_snapshot',permission='one-session-owner-approved-local-metadata-audit',
                license='owner-authorized-private-use-only; no third-party redistribution rights asserted',scope='private_local_metadata',
                allowed=['author','caption','title'],ttl=300,miss_ttl=120,interval=0,priority=0,not_after=int(time.time())+600)))
        for size in (10,100,1000,2475):
            db=root/f'private-{size}.db'
            cold=run(source,requests,p,db,first_n=size);warm=run(source,requests,p,db,first_n=size)
            assert cold['requested']==cold['unique_ids']==cold['new_source_lookups']==size
            assert warm['new_source_lookups']==0 and cold['states']==warm['states']
            assert cold['field_nonnull']==cold['field_proven_from_bound_source']
            assert cold['stop']==warm['stop']=='IDLE' and cold['checkpoint']['jobs']=={'done':size}
            out.append(dict(prefix=size,states=cold['states'],source_receipts=cold['fresh_receipts'],
                        field_proven_nonnull=cold['field_proven_from_bound_source'],cold_lookups=size,warm_lookups=0,
                        source_duplicate_rows=cold['duplicate_source_rows'],source_conflicting_ids=cold['conflicting_source_ids']))
    return {'type':'REAL already stored owner-authorized local metadata; NO new TikTok data; nested input prefixes, no randomness',
            'scope':'private local single run; only aggregate output retained', 'runs':out}
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--source',required=True,type=Path);ap.add_argument('--requests',required=True,type=Path);a=ap.parse_args()
    print(json.dumps(test(a.source,a.requests),indent=2,sort_keys=True))
