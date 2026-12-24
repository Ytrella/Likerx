"""Offline evaluation only. Run in a private directory with the files listed in PERSONAL_100.md."""
import json,numpy as np,time
from tokenizers import Tokenizer
import onnxruntime as rt
t0=time.monotonic()
op=rt.SessionOptions();op.intra_op_num_threads=2
model=rt.InferenceSession('model.onnx',sess_options=op,providers=['CPUExecutionProvider'])
tok=Tokenizer.from_file('tokenizer.json').compile()
def encode(text):
 batch=tok.encode_batch(text)
 x=np.full((len(batch),min(128,max(len(v.ids) for v in batch))),1,dtype=np.int64)
 for i,v in enumerate(batch):x[i,:len(v.ids)]=v.ids[:128]
 mask=(x!=1).astype(np.int64)
 data={'input_ids':x,'attention_mask':mask,'token_type_ids':np.zeros_like(x)}
 v=model.run(None,{k.name:data[k.name] for k in model.get_inputs()})[0]
 if v.ndim==3:v=(v*mask[:,:,None]).sum(1)/mask.sum(1)[:,None]
 return v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-8)
cats=['Книги, чтение, литература, писатели','Техника, электроника и компьютеры','Парфюмерия и духи','Спорт, тренировки и фитнес','Автомобили и машины','Стиль, мода, одежда и обувь','Саморазвитие и мотивация','Аниме и манга','Рецепты еды и приготовление блюд','Финансы, деньги и инвестиции','Уход за собой и красота','Компьютерные игры и киберспорт','Музыка и песни']
refs=encode(cats)
print('load and classes',time.monotonic()-t0)
rows=json.load(open('selection'))
valid={str(i):r for i,r in enumerate(rows) if r.get('cover')}
assert len(rows)==100 and len(valid)>0
for ocr in [False,True]:
 text=[r.get('caption','')+(' '+open(k+'.txt').read() if ocr else '') for k,r in valid.items()]
 t=time.monotonic();scores=np.concatenate([encode(text[i:i+8]) for i in range(0,len(text),8)])@refs.T
 print('OCR',ocr,'sec',time.monotonic()-t)
 labels=json.load(open('labels.json'))
 for threshold,margin in [(0,0),(.35,.05)]:
  pred={}
  for k,s,txt in zip(valid,scores,text):
   if txt.strip() and s.max()>=threshold and np.sort(s)[-1]-np.sort(s)[-2]>=margin:pred[k]=int(s.argmax())
  for mode in ('model','hybrid'):
   if mode=='hybrid':pred.update({k:v['folder'] for k,v in valid.items() if v['folder']>=0})
   print(threshold,mode,len(pred),sum(labels[k]!=None for k in pred),sum(labels[k]==v for k,v in pred.items()))
