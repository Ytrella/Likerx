"""Only column subset (id, scenario, utt) from pinned public CC BY 4.0 MASSIVE. No worker fields."""
import hashlib,json,re,random
from pathlib import Path
import pyarrow.parquet as pq
HERE=Path(__file__).resolve().parent
A=json.loads((HERE/'authored.json').read_text()); LABELS=A['labels'];SEED=250027
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def make(root):
 out=[]; ids=set();texts=set()
 for spl,orig,per,neg in [('calibration','validation',6,2),('heldout','test',16,4)]:
  for lang,loc in [('ru','ru-RU'),('en','en-US')]:
   tab=pq.read_table(root/f'{loc}-{orig}.parquet',columns=['id','scenario','utt'])
   names=json.loads(tab.schema.metadata[b'huggingface'])['info']['features']['scenario']['names']; rows=tab.to_pylist()
   rng=random.Random(f'{SEED}-{spl}-{lang}');rng.shuffle(rows)
   for cname in LABELS+['general','datetime','lists','social']:
    want=per if cname in LABELS else neg; count=0
    for row in rows:
     key=row['id']; s=row['utt'];norm=' '.join(s.casefold().split())
     if names[row['scenario']]!=cname or key in ids or sha(norm) in texts or re.search(r'@|https?://|\d{5}',s):continue
     out.append(dict(id=f'M:{lang}:{key}',origin='MASSIVE',kind='single' if cname in LABELS else 'out_of_scope',source_scenario=cname,split=spl,lang=lang,labels=[cname] if cname in LABELS else [],text=s))
     ids.add(key);texts.add(sha(norm));count+=1
     if count==want:break
    assert count==want,(lang,spl,cname,count)
 for spl,g in A['syn'].items():
  for kind in ['single','multi','unknown','url']:
   for j,v in enumerate(g[kind]):
    if kind in ('single','multi'):ls,lang,s=v; labs=ls.split()
    elif kind=='unknown':lang,s=v.split('|',1);labs=[]
    else:lang='na';s=v;labs=[]
    out.append(dict(id=f'S:{spl}:{kind}:{j}',origin='authored',kind=kind,split=spl,lang=lang,labels=labs,text=s))
 uid=[r['id'] for r in out];assert len(set(uid))==len(out)
 assert len({r['text'].casefold().strip() for r in out})==len(out)
 return out
def manifest(rows):
 return [{**{k:v for k,v in row.items() if k!='text'},'text_sha256':sha(row['text'])} for row in rows]
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--corpus',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 a.out.write_text(json.dumps(manifest(make(a.corpus)),ensure_ascii=False,indent=1)+'\n')
