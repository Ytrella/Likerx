"""CPU only; no network, logging of examples, per-row exports, or local model caches."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
os.environ['TOKENIZERS_PARALLELISM']='false'
from pathlib import Path
import argparse, hashlib, json, re
from collections import Counter
import numpy as np
HERE=Path(__file__).resolve().parent
THRESH={'minilm':.56,'e5':.86}
HASH={'minilm.onnx':'98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f','tokenizer.json':'2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8','e5.onnx':'dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88','e5tokenizer.json':'0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39'}
LOCK={'PROTOCOL.md':'98dc9de3de667d2db792f24552ff20d3199f3b033bb006e7c487763aa8abdeff','prototypes.json':'95b9bae52e46e355306985ae578087dac470e99c5f5d710c16a3b2e5b4f934d9','SUBGROUP.md':'e4a521c9180a24755e20bc55d4371fa5de3cf4d8660cb3411af4ac9e95adc6d1'}
def verify(root,hashes):
    for f,h in hashes.items():
        with (root/f).open('rb') as stream:
            assert hashlib.file_digest(stream,'sha256').hexdigest()==h, 'asset or locked design mismatch'
def load(path):return json.loads(path.read_text(encoding='utf-8'))
def allowed(s):
    return any(c.isalpha() for c in re.sub(r'(?:https?://|www\.)\S+','',s,flags=re.I))
def scores(name,assets,prototypes,captions):
    import onnxruntime as ort
    from tokenizers import Tokenizer
    o=ort.SessionOptions();o.intra_op_num_threads=o.inter_op_num_threads=1
    o.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
    sess=ort.InferenceSession(str(assets/(name+'.onnx')),sess_options=o,providers=['CPUExecutionProvider'])
    tok=Tokenizer.from_file(str(assets/('tokenizer.json' if name=='minilm' else 'e5tokenizer.json')))
    tok.enable_truncation(max_length=128);tok.enable_padding(pad_id=tok.token_to_id('<pad>'),pad_token='<pad>')
    def embed(texts):
        vec=[]
        for i in range(0,len(texts),8):
            b=tok.encode_batch([('query: ' if name=='e5' else '')+s for s in texts[i:i+8]])
            ids=np.array([v.ids for v in b],dtype='int64');m=np.array([v.attention_mask for v in b],dtype='int64')
            z=sess.run(None,{'input_ids':ids,'attention_mask':m,'token_type_ids':np.zeros_like(ids)})[0]
            mf=m.astype('float32')[:,:,None];v=(z*mf).sum(axis=1)/mf.sum(axis=1)
            vec.append(v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9))
        return np.vstack(vec)
    refs=embed([s for vv in prototypes.values() for s in vv])
    valid=[i for i,s in enumerate(captions) if allowed(s)]
    sc=np.full((len(captions),len(prototypes)),-np.inf,dtype='float32')
    if valid:sc[valid]=(embed([captions[i] for i in valid])@refs.T).reshape(len(valid),len(prototypes),2).max(axis=2)
    return sc
def decide(row,t):
    ranking=[int(i) for i in np.argsort(-row,kind='stable') if np.isfinite(row[i])]
    pred={i for i in ranking[:2] if row[i]>=t and row[i]>=row[ranking[0]]-.06}
    return ranking,pred
def ratio(a,b):return a/b if b else None
def metrics(rows,nc):
    n=len(rows);known=sum(bool(g) for g,_,_ in rows);total=sum(len(g) for g,_,_ in rows)
    accepted=sum(bool(p) for _,_,p in rows);unknown_accepted=sum(bool(p) and not g for g,_,p in rows)
    tp=sum(len(g&p) for g,_,p in rows);fp=sum(len(p-g) for g,_,p in rows);fn=total-tp
    return dict(n=n,known=known,unknown=n-known,n_gold_labels=total,uniform_top1=ratio(total,nc*known),
        rank={f'at{k}':dict(known_any_hit=sum(bool(g.intersection(r[:k])) for g,r,_ in rows),
            recovered_gold_labels=sum(len(g.intersection(r[:k])) for g,r,_ in rows)) for k in (1,3,5)},
        accepted=accepted,abstained=n-accepted,coverage=ratio(accepted,n),known_accepted=accepted-unknown_accepted,
        false_accepted_unknown=unknown_accepted,far=ratio(unknown_accepted,n-known),
        accepted_has_gold=sum(bool(g&p) for g,_,p in rows),accepted_exact=sum(bool(p) and p==g for g,_,p in rows),
        tp=tp,fp=fp,fn=fn,micro_p=ratio(tp,tp+fp),micro_r=ratio(tp,tp+fn),micro_f1=ratio(2*tp,2*tp+fp+fn),
        n_multilabel=sum(len(g)>=2 for g,_,_ in rows),multilabel_exact=sum(len(g)>=2 and g==p for g,_,p in rows))
def main(a):
    import onnxruntime,tokenizers
    verify(HERE,LOCK);verify(a.assets,HASH)
    P=load(HERE/'prototypes.json');cats=list(P);assert len(cats)==11 and all(len(v)==2 for v in P.values())
    docs=load(a.captions);ann=load(a.labels)
    assert len(docs)==len(ann)==30
    labs={r['key']:r for r in ann};assert len(labs)==30 and {r['key'] for r in docs}==set(labs)
    assert all(isinstance(r['labels'],list) and set(r['labels'])<=set(cats) and len(set(r['labels']))==len(r['labels']) and type(r['uncertain']) is bool for r in ann)
    script=Counter(r['script'] for r in docs);assert set(script)<={'latin-only','mixed-script','cyrillic-only','other'}
    texts=[r['caption'] for r in docs];assert all(isinstance(s,str) and s.strip() for s in texts)
    y=[{cats.index(x) for x in labs[r['key']]['labels']} for r in docs]
    indices={'all':list(range(30)),'reference_certain':[i for i,r in enumerate(docs) if not labs[r['key']]['uncertain']]}
    out=dict(script_counts=dict(script),versions=dict(onnxruntime=onnxruntime.__version__,tokenizers=tokenizers.__version__,numpy=np.__version__),models={},paired_top1={});hits={}
    for name,t in THRESH.items():
        sc=scores(name,a.assets,P,texts);rows=[(g,*decide(s,t)) for g,s in zip(y,sc)]
        hits[name]=[bool(g.intersection(r[:1])) for g,r,_ in rows]
        out['models'][name]={gr:metrics([rows[i] for i in ix],len(cats)) for gr,ix in indices.items()}
    for gr,ix in indices.items():
        both=[(hits['minilm'][i],hits['e5'][i]) for i in ix if y[i]]
        out['paired_top1'][gr]={'both_right':both.count((1,1)),'both_wrong':both.count((0,0)),'minilm_only':both.count((1,0)),'e5_only':both.count((0,1))}
    a.output.write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('assets','captions','labels','output'):p.add_argument('--'+k,type=Path,required=True)
    main(p.parse_args())
