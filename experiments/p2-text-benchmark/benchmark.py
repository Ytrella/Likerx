#!/usr/bin/env python3
"""Local, synthetic RU/EN classification benchmark. Never opens a socket or loads untrusted pickle."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'): os.environ[k]='1'
os.environ['TOKENIZERS_PARALLELISM']='false'
from pathlib import Path
import argparse,sys,re,time,json,resource,pickle,hashlib,platform,subprocess,datetime
import numpy as np
HERE=Path(__file__).resolve().parent
MODELS=['word','char','minilm','e5']; CLASSES=['cooking','travel','software','fitness','gardening','sewing']
URL=re.compile(r'(?:https?://|www\.)[^\s]+',re.I)
HASH={
'minilm.onnx':'98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f',
'tokenizer.json':'2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8',
'e5.onnx':'dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88',
'e5tokenizer.json':'0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39'}
def sha(p):
  h=hashlib.sha256()
  with open(p,'rb') as f:
    while b:=f.read(1<<20):h.update(b)
  return h.hexdigest()
def clean(t):
  s=URL.sub(' ',t).strip()
  return s if any(c.isalpha() for c in s) else ''
def fixed(): return json.loads((HERE/'fixtures.json').read_text())
def apply(scores,t,m):
  if scores is None:return 'unknown'
  ids=np.argsort(-scores,kind='stable')
  return CLASSES[ids[0]] if scores[ids[0]]>=t and scores[ids[0]]-scores[ids[1]]>=m else 'unknown'
def count(rows,preds):
  accepted=sum(a!='unknown' for a in preds)
  ok=sum(a==b['label'] and a!='unknown' for b,a in zip(rows,preds))
  have=sum(b['label']!='unknown' for b in rows)
  return dict(total=len(rows),correct_assign=ok,wrong_assign=accepted-ok,abstain=len(rows)-accepted,coverage=accepted/len(rows),precision=ok/accepted if accepted else None,topic_denominator=have,topic_recall=ok/have if have else None,outside_false=sum(a!='unknown' and b['label']=='unknown' for a,b in zip(preds,rows)))
def choose(rows,scores):
  choices=[]
  for ti in range(101):
    t=ti/100
    for m in (0,.01,.02,.04,.06,.10,.15):
      x=count(rows,[apply(s,t,m) for s in scores]); c=x['correct_assign']; w=x['wrong_assign'];choices.append((c-2*w,-w,c,t,m))
  return max(choices)[-2:]
def override(prediction,user_label=None):return user_label if user_label is not None else prediction
def ps(): return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
def scale(ms,b):
  r=1000*b/(sum(ms)/len(ms))
  return {'batch':b,'p50_batch_ms':float(np.percentile(ms,50)),'p95_batch_ms':float(np.percentile(ms,95)),'texts_s':r,'estimate_23k_s':23000/r,'estimate_100k_s':100000/r,'raw_ms':ms}
def worker(model,assets):
  rows=fixed(); proto=[r for r in rows if r['split']=='prototype']; cal=[r for r in rows if r['split']=='calibration']; test=[r for r in rows if r['split']=='heldout']
  proto=sorted(proto,key=lambda r:CLASSES.index(r['label'])); tx=[r['text'] for r in proto]
  rss_base=ps(); start=time.perf_counter(); versions={'python':platform.python_version(),'numpy':np.__version__}; sizes={}
  if model in ('word','char'):
    import sklearn
    from sklearn.feature_extraction.text import TfidfVectorizer
    versions['sklearn']=sklearn.__version__
    v=TfidfVectorizer(dtype=np.float32,analyzer='word' if model=='word' else 'char_wb',ngram_range=(1,2) if model=='word' else (3,5)).fit(tx)
    def enc(ss):return v.transform(ss).toarray()
    P=enc(tx);sizes={'lexical_snapshot_pickle_bytes':len(pickle.dumps((v,P),protocol=5)),'features':P.shape[1]}
  else:
    import onnxruntime as ort
    from tokenizers import Tokenizer
    import tokenizers as tk
    versions.update(onnxruntime=ort.__version__,tokenizers=tk.__version__)
    wf=assets/(model+'.onnx');tf=assets/('tokenizer.json' if model=='minilm' else 'e5tokenizer.json')
    o=ort.SessionOptions();o.intra_op_num_threads=1;o.inter_op_num_threads=1;o.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
    session=ort.InferenceSession(str(wf),o,providers=['CPUExecutionProvider'])
    tok=Tokenizer.from_file(str(tf));tok.enable_truncation(max_length=128);tok.enable_padding(pad_id=tok.token_to_id('<pad>'),pad_token='<pad>')
    def enc(ss):
      batch=tok.encode_batch([('query: '+s if model=='e5' else s) for s in ss])
      ids=np.array([x.ids for x in batch],dtype='i8'); mask=np.array([x.attention_mask for x in batch],dtype='i8')
      h=session.run(None,dict(input_ids=ids,attention_mask=mask,token_type_ids=np.zeros_like(ids)))[0];m=mask[:,:,None].astype('f4')
      e=(h*m).sum(axis=1)/m.sum(axis=1); return e/np.maximum(np.linalg.norm(e,axis=1,keepdims=True),1e-9)
    P=np.vstack([enc([s])[0] for s in tx]);sizes={'weights_bytes':wf.stat().st_size,'tokenizer_bytes':tf.stat().st_size,'prototype_bytes':P.nbytes}
  load=time.perf_counter()-start
  def sc(ss):
    cleaned=[clean(x) for x in ss]; valid=[i for i,s in enumerate(cleaned) if s]; out=[None]*len(ss)
    if valid:
      vec=enc([cleaned[i] for i in valid]);scores=(vec@P.T).reshape(-1,len(CLASSES),4).max(axis=-1)
      for i,s in zip(valid,scores):out[i]=s
    return out
  csc=[sc([r['text']])[0] for r in cal];t,m=choose(cal,csc)
  def classify(ss):return [apply(s,t,m) for s in sc(ss)]
  preds=[classify([r['text']])[0] for r in test]
  grouped=[]; text=[r['text'] for r in test]
  for i in range(0,len(test),8): grouped+=classify(text[i:i+8])
  rs=dict(model=model,size=sizes,versions=versions,setup_with_prototypes_s=load,fresh_process_rss_baseline_kib=rss_base,threshold=t,margin=m,calibration=count(cal,[apply(s,t,m) for s in csc]),heldout=count(test,preds),batch8_changed=sum(x!=y for x,y in zip(grouped,preds)),groups={})
  for tag in ('ru','en','url_only','topic','other_text'):
    idx=[i for i,row in enumerate(test) if row['lang']==tag or row['kind']==tag or (tag=='topic' and row['label']!='unknown') or (tag=='other_text' and row['label']=='unknown' and row['kind']=='text')]
    rs['groups'][tag]=count([test[i] for i in idx],[preds[i] for i in idx])
  rs['predictions']=[dict(id=i,label=r['label'],prediction=x,batch8=y) for i,(r,x,y) in enumerate(zip(test,preds,grouped))]
  use=[r['text'] for r in test if r['kind']=='text']; rs['latency']={}
  for b,n in [(1,96),(8,32)]:
    times=[]
    for i in range(n+3):
      ss=[use[(i*b+j)%len(use)] for j in range(b)]; st=time.perf_counter(); classify(ss);dt=(time.perf_counter()-st)*1000
      if i>=3:times.append(dt)
    rs['latency'][str(b)]=scale(times,b)
  rs['peak_rss_classifier_kib']=ps()
  # Secondary unsupervised sanity check on in-domain texts only. No unknown/OOD labels used for fit. K=6 given.
  from sklearn.cluster import KMeans
  from sklearn.metrics import adjusted_rand_score,normalized_mutual_info_score
  te=[r for r in test if r['label']!='unknown']; V=np.vstack([enc([r['text']])[0] for r in te]);labs=[r['label'] for r in te]
  rs['clustering']=[]
  for seed in (17,31,53):
    k=KMeans(n_clusters=6,n_init=10,random_state=seed).fit_predict(V)
    rs['clustering'].append(dict(seed=seed,ari=adjusted_rand_score(labs,k),nmi=normalized_mutual_info_score(labs,k)))
  return rs
def main():
  a=argparse.ArgumentParser();a.add_argument('--assets',type=Path,required=True);a.add_argument('--out',type=Path);a.add_argument('--worker',choices=MODELS);x=a.parse_args()
  cpus=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpus[0]})
  if x.worker:print(json.dumps(worker(x.worker,x.assets)));return
  assert sha(HERE/'fixtures.json')=='d27d5fa35ded926bbbdbc0a715e3bcbbf53cc28cba9f8f0b7038848a7c319ebe'
  for f,h in HASH.items():assert sha(x.assets/f)==h, f
  incl=lambda p,pre:next(l.split(':',1)[1].strip() for l in Path(p).read_text().splitlines() if l.startswith(pre))
  result=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),cpu=incl('/proc/cpuinfo','model name'),memtotal=incl('/proc/meminfo','MemTotal:'),arch=platform.machine(),linux=platform.release(),cpus=cpus,pinned=cpus[0],assets_sha256=HASH,fixture_sha256=sha(HERE/'fixtures.json'))
  result['models']=[json.loads(subprocess.check_output([sys.executable,'-B',str(HERE/'benchmark.py'),'--worker',mode,'--assets',str(x.assets)])) for mode in MODELS]
  if x.out:x.out.write_text(json.dumps(result,ensure_ascii=False,indent=1)+'\n')
  else:print(json.dumps(result))
if __name__=='__main__':main()
