"""Exploratory ceiling: typed user facets + authoritative document fields. Not a language parser."""
import argparse,operator
from bench import Enc,Path,C,ROOT,json,random,np,hashlib
OPS=dict(eq=operator.eq,ge=operator.ge,gt=operator.gt,le=operator.le,lt=operator.lt)
def evaluate(fields,criteria):
 states=[None if k not in fields else bool(OPS[op](fields[k],v)) for k,op,v in criteria]
 return False if any(x is False for x in states) else None if None in states or not states else True
def main():
 p=argparse.ArgumentParser();p.add_argument('--assets',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 import os
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 facets=json.loads((ROOT/'facets_posthoc.json').read_text());docs=[];queries=[]
 for i,row in enumerate(C['pairs']):
  for j,d in enumerate(row[4:]):docs.append((i,j,d,facets[i]['fields'][j]))
  for j,q in enumerate(row[2:4]):queries.append((i,j,q,facets[i]['pred'][j]))
 random.Random(902).shuffle(docs);e=Enc('minilm',a.assets);sc=e.enc([q[2] for q in queries])@e.enc([d[2] for d in docs],'passage: ').T
 # hash reproducible artificial field availability; not an estimate for real captions.
 digest=lambda s:int.from_bytes(hashlib.sha256(s.encode()).digest()[:8],'big')/(2**64)
 rec={}
 for ratio in [0.,.50,1.]:
  correct=wrong=unknown=conflicting=0;both={};ret={}
  for (i,j,_,f),s in zip(queries,sc):
   hits=[];states=[]
   for k in np.argsort(-s,kind='stable')[:5]:
    fam,doc,_,fields=docs[k];present={key:v for key,v in fields.items() if digest(f'2183:{fam}:{doc}:{key}')<ratio}
    st=evaluate(present,f);states.append(st)
    if st is True:hits.append((fam,doc))
   # Present only a verified match (if several pass, similarity orders them).
   g=(i,j); ok=bool(hits) and hits[0]==g
   if not hits:
    unknown+=1
    if all(x is False for x in states):conflicting+=1
   else: correct+=ok;wrong+=not ok
   both.setdefault(i,[]).append(ok);ret[f'{i}:{j}']=('correct' if ok else 'wrong' if hits else 'no_verified_match')
  rec[str(ratio)]=dict(verified_correct=correct,verified_wrong=wrong,no_verified_match=unknown,all_five_conflicting=conflicting,both_queries_verified_correct=sum(all(z) for z in both.values()),by_query=ret)
 ranks=np.argsort(-sc,axis=1,kind='stable');raw=[docs[row[0]][:2]==q[:2] for row,q in zip(ranks,queries)];rec['unfiltered_minilm']=dict(top1_correct=sum(raw),wrong=len(raw)-sum(raw),both_top1=sum(raw[k] and raw[k+1] for k in range(0,len(raw),2)),compliance_verified=False)
 assert evaluate({},[('a','eq',True)]) is None
 assert evaluate({'a':False},[('b','eq',0),('a','eq',True)]) is False
 assert evaluate({'n':6},[('n','gt',5),('n','le',6)]) is True
 assert rec['0.0']['no_verified_match']==24
 a.out.write_text(json.dumps({'posthoc':True,'availability':rec},indent=1)+'\n')
if __name__=='__main__':main()
