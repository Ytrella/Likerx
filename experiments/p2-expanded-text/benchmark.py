#!/usr/bin/env python3
"""Offline two-stage evaluation, fixed public IDs + independent authored challenge. No network."""
import os
for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:os.environ[key]='1'
os.environ['TOKENIZERS_PARALLELISM']='false'
import argparse,hashlib,json,re,platform,time,resource,subprocess,sys,random,gzip,csv
from pathlib import Path
import numpy as np
from dataset import make,manifest,A,LABELS,HERE
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import adjusted_rand_score,normalized_mutual_info_score
from sklearn.cluster import KMeans
from scipy import sparse
H={'minilm.onnx':'98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f','tokenizer.json':'2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8','e5.onnx':'dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88','e5tokenizer.json':'0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39'}
MODELS=['tfidf','minilm','e5']
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  while b:=f.read(1<<20):h.update(b)
 return h.hexdigest()
def clean(s):
 v=re.sub(r'(?:https?://|www\.)[^\s]+',' ',s,flags=re.I).strip()
 return v if any(c.isalpha() for c in v) else ''
def setpred(s,t,g):
 rank=np.argsort(-s,axis=1,kind='stable')[:,:2]
 out=np.zeros(s.shape,dtype=bool)
 for j in range(2):
  rr=rank[:,j];idx=np.arange(len(s)); vals=s[idx,rr];out[idx,rr]=(vals>=t)&(vals>=s.max(axis=1)-g)&(vals>0)
 return out
def stats(y,p):
 tp=(p&y).sum(0);fp=(p&~y).sum(0);fn=(~p&y).sum(0)
 def ratio(a,b):return a/np.maximum(1,b)
 n=len(y); active=p.any(1); ss=int(active.sum())
 return dict(n=n,tp=int(tp.sum()),fp=int(fp.sum()),fn=int(fn.sum()),micro_p=float(ratio(tp.sum(),(tp+fp).sum())),micro_r=float(ratio(tp.sum(),(tp+fn).sum())),micro_f1=float(ratio(2*tp.sum(),(2*tp+fp+fn).sum())),macro_p=float(ratio(tp,tp+fp).mean()),macro_r=float(ratio(tp,tp+fn).mean()),macro_f1=float(ratio(2*tp,2*tp+fp+fn).mean()),exact_set=float((p==y).all(1).mean()),accepted=ss,abstain=n-ss,coverage=ss/n,false_accept_empty=int((active&~y.any(1)).sum()),gold_empty=int((~y.any(1)).sum()),both_exact=int(((p==y).all(1)&(y.sum(1)>1)).sum()))
def fit(s,y):
 sw=[];best=None
 for i in range(101):
  t=i/100
  for g in (0,.01,.02,.04,.08,.15,1.):
   c=stats(y,setpred(s,t,g));sw.append([t,g,c['micro_p'],c['micro_r'],c['micro_f1'],c['coverage']]);key=(c['micro_f1'],c['micro_p'],t,-g)
   if best is None or key>best[0]:best=(key,t,g)
 return best[1:],sw
class Embed:
 def __init__(self,model,assets):
  self.model=model
  if model=='tfidf':return
  import onnxruntime as ort
  from tokenizers import Tokenizer
  o=ort.SessionOptions();o.intra_op_num_threads=1;o.inter_op_num_threads=1;o.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
  self.sess=ort.InferenceSession(str(assets/(model+'.onnx')),sess_options=o,providers=['CPUExecutionProvider'])
  self.tok=Tokenizer.from_file(str(assets/('tokenizer.json' if model=='minilm' else 'e5tokenizer.json')))
  self.tok.enable_truncation(max_length=128);self.tok.enable_padding(pad_id=self.tok.token_to_id('<pad>'),pad_token='<pad>')
 def fit(self,txt):
  if self.model=='tfidf':
   self.feat=[TfidfVectorizer(analyzer='word',ngram_range=(1,2),dtype=np.float32).fit(txt),TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),dtype=np.float32).fit(txt)]
 def transform(self,txt,prefix='query: '):
  if self.model=='tfidf':return (sparse.hstack([v.transform(txt) for v in self.feat],format='csr')/np.sqrt(2)).astype('f4').toarray()
  res=[]
  for i in range(0,len(txt),8):
   z=self.tok.encode_batch([(prefix+t if self.model=='e5' else t) for t in txt[i:i+8]])
   ids=np.array([v.ids for v in z],dtype='i8');m=np.array([v.attention_mask for v in z],dtype='i8')
   h=self.sess.run(None,dict(input_ids=ids,attention_mask=m,token_type_ids=np.zeros_like(ids)))[0];mf=m[:,:,None].astype('f4')
   v=(h*mf).sum(1)/mf.sum(1);res.append(v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9))
  return np.vstack(res)
def searchitems():
 docs=[];qs=[]
 for i,(lang,q,d1,d2,d0) in enumerate(A['searches']):
  qs.append(dict(q=i,lang=lang,text=q,rel={f'd{i}a':2,f'd{i}b':1}))
  docs.extend([(f'd{i}a',d1),(f'd{i}b',d2),(f'd{i}c',d0)])
 random.Random(74).shuffle(docs);return docs,qs
def retr(scores):
 docs,qs=searchitems();per=[]
 for i,q in enumerate(qs):
  order=np.argsort(-scores[i],kind='stable');rr=[docs[j][0] for j in order if np.isfinite(scores[i,j])]
  rel=q['rel']; vals=[rel.get(d,0) for d in rr]; nd=sum((2**z-1)/np.log2(k+2) for k,z in enumerate(vals[:5]))/(3+1/np.log2(3))
  per.append(dict(query=i,lang=q['lang'],ndcg5=float(nd),mrr10=next((1/(k+1) for k,v in enumerate(vals[:10]) if v>0),0.),recall5=sum(v>0 for v in vals[:5])/2,top5=rr[:5]))
 def avg(p):return {**{k:float(np.mean([r[k] for r in p])) for k in ('ndcg5','mrr10','recall5')},'n':len(p)}
 return {'all':avg(per),'by_language':{l:avg([v for v in per if v['lang']==l]) for l in ['ru','en','mix']},'per_query':per}
def worker(model,root,assets):
 corpus=make(root); assert manifest(corpus)==json.loads((HERE/'manifest.json').read_text())
 e=Embed(model,assets);proto=[s for ss in A['prototypes'] for s in ss];e.fit(proto);pv=e.transform(proto)
 labels=lambda row:[name in row['labels'] for name in LABELS]
 def calc(rows):
  t=[clean(r['text']) for r in rows];ix=[i for i,key in enumerate(t) if key];v=e.transform([t[i] for i in ix]);allv=np.zeros((len(rows),v.shape[1]),dtype='f4');allv[ix]=v
  sim=(allv@pv.T).reshape(len(rows),len(LABELS),4).max(2);sim[[i for i,s in enumerate(t) if not s]]=-2.
  return sim,np.array([labels(x) for x in rows],dtype=bool),allv
 cal=[x for x in corpus if x['split']=='calibration'];test=[x for x in corpus if x['split']=='heldout'];random.Random(73).shuffle(cal);random.Random(74).shuffle(test)
 cs,cy,_=calc(cal);(t,g),sw=fit(cs,cy); st=time.perf_counter();s,y,v=calc(test); pred=setpred(s,t,g);classsecs=time.perf_counter()-st
 gates={'all':np.ones(len(test),bool)}
 for f in ['lang','origin','kind']:
  for k in sorted(set(x[f] for x in test)):gates[f+':'+k]=np.array([r[f]==k for r in test])
 rs=dict(threshold=t,gap=g,grid=sw,calibration=stats(cy,setpred(cs,t,g)),heldout={k:stats(y[j],pred[j]) for k,j in gates.items()},per_class={},heldout_batch_seconds=classsecs)
 for j,lab in enumerate(LABELS):rs['per_class'][lab]=stats(y[:,j:j+1],pred[:,j:j+1])
 rs['predictions']=[{'id':r['id'],'gold':r['labels'],'assigned':[a for a,j in zip(LABELS,p) if j]} for r,p in zip(test,pred)]
 subset=gates['origin:MASSIVE']&gates['kind:single'];gt=y[subset].argmax(1);rs['cluster']=[]
 for seed in [17,31,53]:
  cats=KMeans(n_clusters=len(LABELS),n_init=10,random_state=seed).fit_predict(v[subset])
  rs['cluster'].append([seed,adjusted_rand_score(gt,cats),normalized_mutual_info_score(gt,cats)])
 docs,qs=searchitems();d=[x[1] for x in docs];e.fit(d);dv=e.transform(d,'passage: ');qv=e.transform([q['text'] for q in qs],'query: ');vals=qv@dv.T
 if model=='tfidf':vals=np.where(vals>0,vals,-np.inf)
 rs['retrieval']=retr(vals)
 order=np.argsort(-vals,axis=1,kind='stable');ranks=np.full(vals.shape,0,dtype=int)
 for i,row in enumerate(order):
  for rank,j in enumerate(row):
   if np.isfinite(vals[i,j]):ranks[i,j]=rank+1
 rs['ranks']=ranks.tolist();rs['peak_rss_kib_whole_worker']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
 return rs
def main():
 p=argparse.ArgumentParser();p.add_argument('--corpus',required=True,type=Path);p.add_argument('--assets',required=True,type=Path);p.add_argument('--worker',choices=MODELS);p.add_argument('--out',type=Path);p.add_argument('--sweep',type=Path);a=p.parse_args(); avail=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{avail[0]})
 if a.worker: print(json.dumps(worker(a.worker,a.corpus,a.assets)));return
 for f,h in H.items():assert digest(a.assets/f)==h
 assert digest(HERE/'authored.json')=='d1f0a4593d987ef7a1ccc8341fb876ea0b3011d29a8953a19f12ff0913b3cad6'
 assert digest(HERE/'manifest.json')=='50f5aa0a8b5edbb369e690190bb223ace30cbe73b34527ed72ce81ae1240e196'
 start=time.perf_counter()
 res={m:json.loads(subprocess.check_output([sys.executable,'-B',str(HERE/'benchmark.py'),'--assets',str(a.assets),'--corpus',str(a.corpus),'--worker',m])) for m in MODELS}
 rr=0.
 for m in ['e5','tfidf']:
  rank=np.array(res[m]['ranks']);rr=rr+np.where(rank>0,1/(60+rank),0.)
 hybrid=retr(rr)
 with a.sweep.open('w') as f:
  w=csv.writer(f);w.writerow(['model','t','g','micro_precision','micro_recall','micro_f1','coverage'])
  for m in MODELS:
   del res[m]['ranks']
   for row in res[m].pop('grid'):w.writerow([m,*row])
 out={'models':res,'hybrid':hybrid,'wall_seconds':time.perf_counter()-start,'versions':{},'hashes':{f.name:digest(f) for f in a.corpus.glob('*.parquet')},'arch':platform.machine(),'pinned':avail[0],'os':platform.release(),'allowed_cpus':avail}
 import importlib.metadata
 for k in ['pyarrow','numpy','onnxruntime','tokenizers','scikit-learn','scipy']:out['versions'][k]=importlib.metadata.version(k)
 a.out.write_text(json.dumps(out,ensure_ascii=False,indent=1)+'\n')
if __name__=='__main__':main()
