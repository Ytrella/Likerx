"""Generate offline fixed tokenizer fixtures and host golden outputs. No network."""
import argparse, json, hashlib, os
from pathlib import Path
import numpy as np
from tokenizers import Tokenizer
import onnxruntime as ort
TEXT=['Недорогие китайские ноутбуки для игр','Affordable gaming laptops from Chinese brands','Упражнения для осанки и спины','Training a strong back with simple movements','Небольшой стартовый капитал для бизнеса','Cold weather fragrances for men','Питание: как увеличить protein в обеде','Медленный тёплый вечер и запах древесины']
HASH='783fea82d71a58179b830a4dbd2d58447e640609e98eedf9ffa12622d375a672'
TOK='2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8'
AVX='98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f'
def digest(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def main():
 a=argparse.ArgumentParser();a.add_argument('--arm',required=True);a.add_argument('--avx',required=True);a.add_argument('--tokenizer',required=True);a.add_argument('--out',required=True,type=Path);z=a.parse_args()
 for path,target in [(z.arm,HASH),(z.avx,AVX),(z.tokenizer,TOK)]:assert digest(path)==target
 tok=Tokenizer.from_file(z.tokenizer);tok.enable_truncation(max_length=128)
 raw=[tok.encode(x).ids for x in TEXT]; pad=tok.token_to_id('<pad>'); assert pad==1
 def session(path):
  o=ort.SessionOptions();o.intra_op_num_threads=2;o.inter_op_num_threads=1
  return ort.InferenceSession(path,sess_options=o,providers=['CPUExecutionProvider'])
 def score(sess,rows):
  ll=max(map(len,rows)); ids=np.array([r+[pad]*(ll-len(r)) for r in rows],np.int64)
  masks=np.array([[1]*len(r)+[0]*(ll-len(r)) for r in rows],np.int64)
  h=sess.run(None,dict(input_ids=ids,attention_mask=masks,token_type_ids=np.zeros_like(ids)))[0]
  assert h.shape==(len(rows),ll,384)
  m=masks[:,:,None].astype('f4'); e=(h*m).sum(1)/m.sum(1);return e/np.linalg.norm(e,axis=1,keepdims=True)
 arm=session(z.arm);avx=session(z.avx)
 singles=np.vstack([score(arm,[r]) for r in raw]); batch=score(arm,raw);x86=score(avx,raw)
 getcos=lambda a,b:np.sum(a*b,1)
 report={'model_arm_bytes':os.stat(z.arm).st_size,'tokenizer_sha256':TOK,'model_sha256':HASH,'avx_sha256':AVX,'token_counts':list(map(len,raw)),'min_cos_arm_graph_vs_avx2_graph_batch8_on_x86':float(min(getcos(batch,x86))),'min_cos_same_graph_batch1_vs_batch8_on_x86':float(min(getcos(batch,singles))),'runtime':ort.__version__,'provider':'CPU x86_64; never ARM measurement'}
 z.out.mkdir(exist_ok=True,parents=True)
 (z.out/'fixtures.json').write_text(json.dumps(dict(text=TEXT,ids=raw,pad=pad,gold1=singles.round(6).tolist(),gold8=batch.round(6).tolist()),ensure_ascii=False,separators=(',',':'))+'\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
