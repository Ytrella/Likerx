"""Reproduce aggregate-only schema check of CC BY 4.0 author annotations. No TikTok, no media.
Only reads post_id and two researcher-supplied review variables, no annotator details, statements or comments.
No private inputs. Optional --id-index writes EXCLUSIVELY public IDs to external local-only folder.
"""
import argparse,collections,hashlib,io,json,re
from pathlib import Path
import urllib.request as U,urllib.parse as P
import pyarrow.parquet as pq
REV='64cc76147d2ffa0181d30b637e9180e660d0c454'
FILE='data/saxony_2024/annotations.parquet'
URL=f'https://huggingface.co/datasets/tomasruiz/PoliTok-DE/resolve/{REV}/{FILE}'
EXPECTED='031404ab12d4cf50847d32f36b770a1729e684bb74fb238e53b8c4693cd5fa18'
class Allowed(U.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,hdrs,new):
        u=P.urlsplit(new);host=u.hostname or ''
        if u.scheme!='https' or not(host=='huggingface.co' or host.endswith(('.hf.co','.huggingface.co'))):raise ValueError('outside the publisher hosting boundary')
        return super().redirect_request(req,fp,code,msg,hdrs,new)
def run(out):
    req=U.Request(URL,headers={'User-Agent':'Likerx / public dataset structure study'})
    with U.build_opener(Allowed).open(req,timeout=35) as resp:
        if resp.status!=200:raise ValueError('no public table')
        b=resp.read(34689)
    if len(b)!=34688 or hashlib.sha256(b).hexdigest()!=EXPECTED:raise ValueError('Unexpected file; stop')
    fields=['is_hedonic_entertainment','is_eudaimonic_entertainment']
    pf=pq.ParquetFile(io.BytesIO(b));rows=pf.read(columns=['post_id']+fields).to_pylist()
    ids=set(); per_id=collections.defaultdict(lambda: collections.defaultdict(set));valid=0;counts=collections.Counter()
    for row in rows:
        i=row['post_id']
        if not isinstance(i,str) or not re.fullmatch(r'[0-9]{15,22}',i):continue
        valid+=1;ids.add(i)
        for field in fields:
            x=row[field]
            if x is not None and str(x).strip():
                counts[field]+=1;per_id[i][field].add(str(x).strip())
    ambiguous={field:sum(len(f[field])>1 for f in per_id.values())for field in fields}
    annotated={field:sum(bool(f[field]) for f in per_id.values())for field in fields}
    if out:
        dst=Path(out);dst.parent.mkdir(exist_ok=True,parents=True);dst.write_text('\n'.join(sorted(ids))+'\n')
    return dict(revision=REV,file_sha256=EXPECTED,size=len(b),annotation_rows=len(rows),valid_string_id_rows=valid,unique_post_ids=len(ids),repeated_rows_by_id=valid-len(ids),field_nonempty_rows=dict(counts),ids_with_nonempty_labels=annotated,ids_with_disagreeing_nonempty_labels=ambiguous,source_license='CC BY 4.0 on dataset; not a licence to underlying video or caption',platform_requests=0,media_downloads=0,personal_records_accessed=0)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--id-index',default=None);print(json.dumps(run(p.parse_args().id_index),indent=2,sort_keys=True))
