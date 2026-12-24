"""Local proxy only. Reads no personal archive. No networking. Output only aggregates."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
os.environ['TOKENIZERS_PARALLELISM']='false'
import argparse,hashlib,itertools,json,platform,random,re,time
from pathlib import Path
from collections import Counter
import numpy as np
import pyarrow.parquet as pq
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score as ari
from sklearn.feature_extraction.text import TfidfVectorizer
from scipy.sparse import hstack
ROOT=Path(__file__).resolve().parent;C=json.loads((ROOT/'challenge.json').read_text());L=list(C['cat']); P=[s.split('_')[0] for s in L]
HASH={'minilm.onnx':'98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f','tokenizer.json':'2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8','e5.onnx':'dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88','e5tokenizer.json':'0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39'}
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
class Enc:
 def __init__(self,name,assets):
  self.name=name
  if name=='tfidf':return
  import onnxruntime as ort
  from tokenizers import Tokenizer
  o=ort.SessionOptions();o.intra_op_num_threads=1;o.inter_op_num_threads=1;o.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
  self.s=ort.InferenceSession(str(assets/(name+'.onnx')),sess_options=o,providers=['CPUExecutionProvider'])
  self.t=Tokenizer.from_file(str(assets/('tokenizer.json' if name=='minilm' else 'e5tokenizer.json')))
  self.t.enable_truncation(max_length=128);self.t.enable_padding(pad_id=self.t.token_to_id('<pad>'),pad_token='<pad>')
 def fit(self,ss):
  if self.name=='tfidf':self.ff=[TfidfVectorizer(analyzer=a,ngram_range=b,dtype=np.float32).fit(ss) for a,b in [('word',(1,2)),('char_wb',(3,5))]]
 def enc(self,ss,prefix='query: '):
  if self.name=='tfidf':return (hstack([v.transform(ss) for v in self.ff]).tocsr()/np.sqrt(2)).toarray().astype('f4')
  out=[]
  for i in range(0,len(ss),8):
   b=self.t.encode_batch([(prefix+x if self.name=='e5' else x) for x in ss[i:i+8]]);ids=np.asarray([x.ids for x in b],'i8');m=np.asarray([x.attention_mask for x in b],'i8')
   h=self.s.run(None,{'input_ids':ids,'attention_mask':m,'token_type_ids':np.zeros_like(ids)})[0]
   mf=m[:,:,None].astype('f4');v=(mf*h).sum(1)/mf.sum(1);out.append(v/np.maximum(1e-9,np.linalg.norm(v,axis=1,keepdims=True)))
  return np.vstack(out)
def data(root,prev):
 old_ids={r['id'].split(':')[-1] for r in prev if r['origin']=='MASSIVE'};used=set(old_ids);texts={r['text_sha256'] for r in prev}
 splits={}; sig=hashlib.sha256()
 for sp,kk,oo,du in [('validation',10,8,24),('test',14,12,36)]:
  bylang={}
  for lang,loc in [('en','en-US'),('ru','ru-RU')]:
   t=pq.read_table(root/f'{loc}-{sp}.parquet',columns=['id','intent','utt']); names=json.loads(t.schema.metadata[b'huggingface'])['info']['features']['intent']['names']
   bylang[lang]=[(r['id'],names[r['intent']],r['utt']) for r in t.to_pylist()]
  rows=[];rr=random.Random('hier-'+sp)
  for cls in L+C['near']+C['far']:
   kind='known' if cls in L else ('near' if cls in C['near'] else 'far')
   for j in range(kk if kind=='known' else oo):
    lang=['en','ru'][j%2];pool=bylang[lang]
    cands=[r for r in pool if r[1]==cls and r[0] not in used and hashlib.sha256(r[2].encode()).hexdigest() not in texts and hashlib.sha256(' '.join(r[2].casefold().split()).encode()).hexdigest() not in texts and not re.search(r'@|https?://|\d{5}',r[2])]
    if not cands:continue
    key,_,s=rr.choice(cands);used.add(key);texts.update([hashlib.sha256(s.encode()).hexdigest(),hashlib.sha256(' '.join(s.casefold().split()).encode()).hexdigest()])
    rows.append(dict(text=s,kind=kind,lang=lang,gold=[cls] if cls in L else [],oracle=cls))
    sig.update((sp+lang+key+s).encode())
  known=[r for r in rows if r['kind']=='known']; pairs=list(itertools.combinations(known,2));rr.shuffle(pairs);count=0
  for a,b in pairs:
   if a['oracle'].split('_')[0]==b['oracle'].split('_')[0]:continue
   if (a['lang']!=b['lang'])!=(count%2==0):continue
   rows.append(dict(text=a['text']+'; '+('also ' if b['lang']=='en' else 'и ещё ')+b['text'],kind='two',lang='mix' if a['lang']!=b['lang'] else a['lang'],gold=a['gold']+b['gold'],oracle=None))
   count+=1
   if count==du:break
  for i in range(5):rows.append(dict(text=f'https://example.invalid/{sp}/transport/{i}',kind='url',lang='none',gold=[],oracle=None))
  rr.shuffle(rows);splits[sp]=rows
 return splits,sig.hexdigest()
def agg(v):
 v=np.asarray(v);return dict(min=float(v.min()),median=float(np.median(v)),max=float(v.max()))
def search(e):
 docs=[];queries=[];pairs=C['pairs']
 for i,row in enumerate(pairs):
  lang,typ,q0,q1,d0,d1,n0,n1=row
  for j,s in enumerate([d0,d1,n0,n1]):docs.append((i,j,s))
  for j,s in enumerate([q0,q1]):queries.append((i,j,lang,typ,s))
 random.Random(902).shuffle(docs); ss=[d[2] for d in docs];e.fit(ss)
 v=e.enc(ss,'passage: ');q=e.enc([w[4] for w in queries]);sc=q@v.T
 res=[]
 for (fam,j,lang,typ,_),s in zip(queries,sc):
  a=next(k for k,d in enumerate(docs) if d[:2]==(fam,j));b=next(k for k,d in enumerate(docs) if d[:2]==(fam,1-j))
  rank=np.argsort(-s,kind='stable').tolist().index(a)+1
  res.append(dict(family=fam,lang=lang,kind=typ,rank=rank,win=bool(s[a]>s[b]),margin=float(s[a]-s[b])))
 def summarize(rows):
  families=set(r['family'] for r in rows);rr=[v['rank'] for v in rows]
  both=sum(all(r['win'] for r in rows if r['family']==i) for i in families)
  return dict(n=len(rows),families=len(families),both=both,half_wins=sum(r['win'] for r in rows),top1=rr.count(1),recall5=sum(k<=5 for k in rr)/len(rr),mrr10=float(np.mean([1/k if k<=10 else 0 for k in rr])))
 return {'all':summarize(res),'by_operator':{k:summarize([r for r in res if r['kind']==k]) for k in set(r['kind'] for r in res)},'by_lang':{k:summarize([r for r in res if r['lang']==k]) for k in ['en','ru','mix']},'per_query':res}
def clustering(v,rows):
 idx=[i for i,r in enumerate(rows) if r['kind']=='known'];v=v[idx];g=np.array([rows[i]['oracle'] for i in idx]);parent=np.array([s.split('_')[0] for s in g])
 def partition(z,truth,k):
  outs=[];fit=[];seeds=list(range(621,631))
  for seed in seeds:
   rng=np.random.default_rng(seed);sub=rng.choice(len(z),int(.8*len(z)),replace=False)
   pred=KMeans(n_clusters=k,random_state=seed,n_init=10).fit(z[sub]).predict(z);outs.append(pred);fit.append(ari(truth,pred))
  return dict(n=len(z),reference_ARI=agg(fit),stability_pair_ARI=agg([ari(a,b) for a,b in itertools.combinations(outs,2)]))
 return dict(parent=partition(v,parent,4),leaf_flat=partition(v,g,8),within_true_parent={p:partition(v[parent==p],g[parent==p],2) for p in sorted(set(parent))})
TS=np.arange(102)/100
def prepare(scores,y,kinds):
 ranks=np.argsort(-scores,axis=1,kind='stable')[:,:2];mask=np.zeros(scores.shape,bool)
 row=np.arange(len(y));mask[row,ranks[:,0]]=1;mask[row,ranks[:,1]]=scores[row,ranks[:,1]]>=scores.max(1)-.06
 p=(scores[None,:,:]>=TS[:,None,None])&mask[None,:,:];active=p.any(2)
 return dict(tp=(p&y).sum(2),fp=(p&~y).sum(2),fn=(~p&y).sum(2),active=active,exact=(p==y).all(2),kinds=np.array(kinds),both=(p&y).sum(2)==2)
def choose(z,ix,limited):
 tp=z['tp'][:,ix].sum(1);fp=z['fp'][:,ix].sum(1);fn=z['fn'][:,ix].sum(1);f1=2*tp/np.maximum(1,2*tp+fp+fn);p=tp/np.maximum(1,tp+fp)
 ok=np.ones(len(TS),bool)
 if limited:
  for k in ['near','far']:ok&=z['active'][:,ix[z['kinds'][ix]==k]].mean(1)<=.1
 return max(np.flatnonzero(ok),key=lambda i:(f1[i],p[i],TS[i]))
def metrics(z,i):
 tp=int(z['tp'][i].sum());fp=int(z['fp'][i].sum());fn=int(z['fn'][i].sum());a=z['active'][i]
 return dict(t=float(TS[i]),tp=tp,fp=fp,fn=fn,micro_p=tp/max(1,tp+fp),micro_r=tp/max(1,tp+fn),micro_f1=2*tp/max(1,2*tp+fp+fn),coverage=float(a.mean()),accepted={k:[int(a[z['kinds']==k].sum()),int((z['kinds']==k).sum())] for k in sorted(set(z['kinds']))},both_exact=int(z['exact'][i,z['kinds']=='two'].sum()),known_exact=int(z['exact'][i,z['kinds']=='known'].sum()))
def openset(e,data):
 proto=[t for kv in C['cat'].values() for t in kv];e.fit(proto);pr=e.enc(proto)
 dat={};vv={}
 for sp,rows in data.items():
  ok=[i for i,r in enumerate(rows) if not re.fullmatch(r'https?://\S+',r['text'])];v=e.enc([rows[i]['text'] for i in ok]);vv[sp]=np.zeros((len(rows),v.shape[1]),'f4');vv[sp][ok]=v
  sc=np.full((len(rows),len(L)),-2.,dtype='f4');sc[ok]=(v@pr.T).reshape(len(ok),len(L),2).max(2)
  dat[sp]=prepare(sc,np.array([[k in r['gold'] for k in L] for r in rows],bool),[r['kind'] for r in rows])
 z=dat['validation'];ix=np.arange(len(z['kinds']));out={}
 for typ,safe in [('f1',False),('far_and_near_cap',True)]:
  i=choose(z,ix,safe);loc=[];faith=[]
  for seed in range(50):
   rg=np.random.default_rng(seed+1201);ids=np.concatenate([rg.choice(ix[z['kinds']==k],(z['kinds']==k).sum(),replace=True) for k in sorted(set(z['kinds']))])
   h=choose(z,ids,safe);loc.append(TS[h]);faith.append(metrics(dat['test'],h)['coverage'])
  out[typ]=dict(calibration=metrics(z,i),test=metrics(dat['test'],i),bootstrap_threshold=agg(loc),bootstrap_test_coverage=agg(faith))
 return out,clustering(vv['test'],data['test'])
def main():
 p=argparse.ArgumentParser();p.add_argument('--assets',type=Path,required=True);p.add_argument('--corpus',type=Path,required=True);p.add_argument('--previous-manifest',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 for f,h in HASH.items():assert digest(a.assets/f)==h
 assert digest(a.previous_manifest)=='50f5aa0a8b5edbb369e690190bb223ace30cbe73b34527ed72ce81ae1240e196'
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});st=time.perf_counter()
 rows,id_hash=data(a.corpus,json.loads(a.previous_manifest.read_text()));out={'selection_digest':id_hash,'fixture_digest':digest(ROOT/'challenge.json'),'groups':{s:dict(Counter(r['kind'] for r in g)) for s,g in rows.items()},'models':{}}
 for name in ['tfidf','minilm','e5']:
  e=Enc(name,a.assets);s=search(e);o,k=openset(e,rows);out['models'][name]=dict(search=s,openset=o,clusters=k);del e
 out['wall_seconds']=time.perf_counter()-st;out['arch']=platform.machine()
 a.out.write_text(json.dumps(out,ensure_ascii=False,indent=1)+'\n')
if __name__=='__main__':main()
