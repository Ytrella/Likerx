"""Hybrid index latency only. 54 synthetic docs replicated to 23k/100k; no scale relevance claim."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import json,sys,time,sqlite3,tempfile,statistics,re,resource
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'p2-expanded-text'))
import importlib.util
spec=importlib.util.spec_from_file_location('expanded_benchmark',ROOT.parent/'p2-expanded-text'/'benchmark.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);Embed,searchitems=mod.Embed,mod.searchitems
def topvec(x,q,k=20):
 s=x@q; sub=np.argpartition(s,-k)[-k:];return [int(i)+1 for i in sub[np.argsort(-s[sub],kind='stable')]]
def lex(db,query):
 tokens=re.findall(r'[^\W\d_]{3,}',query.lower(),flags=re.UNICODE)[:8]
 if not tokens:return []
 term=' OR '.join('"'+t+'"' for t in tokens)
 return [r[0] for r in db.execute('SELECT rowid FROM snippets WHERE snippets MATCH ? ORDER BY bm25(snippets) LIMIT 20',(term,))]
def rrf(a,b):
 z={}
 for li in (a,b):
  for i,v in enumerate(li,1):z[v]=z.get(v,0)+1/(60+i)
 return sorted(z,key=lambda i:(-z[i],i))[:20]
def stats(ms):return dict(p50_ms=float(np.percentile(ms,50)),p95_ms=float(np.percentile(ms,95)),n=len(ms))
def work(n,docs,qs,dv,qv):
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp)/'index.sqlite';vp=Path(tmp)/'vec.npy'; db=sqlite3.connect(p)
  db.execute('CREATE VIRTUAL TABLE snippets USING fts5(body, tokenize="unicode61")')
  rng=np.random.default_rng(42); ids=rng.integers(len(docs),size=n)
  t=time.perf_counter();db.executemany('INSERT INTO snippets(rowid,body) VALUES (?,?)',((i+1,docs[j][1]) for i,j in enumerate(ids)));db.commit();fts_build=time.perf_counter()-t
  t=time.perf_counter();np.save(vp,dv[ids]);vv=np.load(vp,mmap_mode='r');vec_build=time.perf_counter()-t
  for i,q in enumerate(qs):rrf(lex(db,q['text']),topvec(vv,qv[i]))
  ms={'fts':[],'vector':[],'hybrid':[]}
  for _ in range(3):
   for i,q in enumerate(qs):
    t=time.perf_counter();a=lex(db,q['text']);ms['fts'].append((time.perf_counter()-t)*1000)
    t=time.perf_counter();b=topvec(vv,qv[i]);ms['vector'].append((time.perf_counter()-t)*1000)
    t=time.perf_counter();c=rrf(lex(db,q['text']),topvec(vv,qv[i]));ms['hybrid'].append((time.perf_counter()-t)*1000)
    assert 0<len(c)<=20 and len(c)==len(set(c))
  return {'n':n,'unique_source_docs':len(docs),'query_count':len(qs),'fts_bytes':p.stat().st_size,'float32_vector_bytes':vp.stat().st_size,'fts_build_s':fts_build,'vector_copy_build_s':vec_build,'latency':{k:stats(v) for k,v in ms.items()}}
if __name__=='__main__':
 assert rrf([1,2],[2,3])[0]==2
 docs,qs=searchitems();e=Embed('minilm',Path(sys.argv[1]));dv=e.transform([d[1] for d in docs]);qv=e.transform([q['text'] for q in qs]);assert dv.shape==(54,384)
 print(json.dumps({'mode':'precomputed repeated real model vectors from 54 synthetic docs; x86 latency only','results':[work(n,docs,qs,dv,qv) for n in (23000,100000)],'whole_process_peak_rss_mib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024},indent=2))
