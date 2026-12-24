"""Frozen generator: non-user inputs, HF 0.21.4 tokenizer + same graph CPU gold. Writes public synthetic fixtures ONLY."""
from pathlib import Path
import random, hashlib, struct, sys
import numpy as np
from tokenizers import Tokenizer
import onnxruntime as ort
A=Path(sys.argv[1]); OUT=Path(sys.argv[2]);OUT.mkdir(exist_ok=True)
text=['', ' ', 'Привет, мир!', 'HELLO world', 'ё е\u0308 e\u0301 é','汉字 𐍈 Καλημέρα','👩🏾‍💻🎮✨','👨‍👩‍👧‍👦 🇷🇺','Hi\tмир\r\n#AI', 'Шмот / чит на фпс, имба', 'no cap, GPU тащит #pcgaming','«Пшик» — вкусно?','ＡＢＣ ① ﬁ Å','🚴 #велик\u200d #треня','(╯°□°）╯︵ ┻━┻','こんにちは ٥٢','مرحبا שלום','<s> <mask> </s>','before<unk>after','A\0B', 'A\u200bB\ufeffC', 'déjà vu & ёж','word '*160,'а'*400,'💜'*135,'https://example.invalid/only','line1\nстрока 2','\u00a0\u202f\u3000','финтех 2к25!!!','🇺🇸/🇬🇧 смешанная речь','SkinCare #уход','Техника: Android 14']
seed=list(text);rnd=random.Random(19843)
parts=['ноут','👩🏽‍🚀','рИл','!?#','хэштег','🤌','для','work-life','2019','𐐷','𝟭','façade','\u200d','w/','e\u0301','\t',' ','  ','КРИНЖ','мб','か','12,5','х3','<pad>','\r\n','\u205f','\u0308','a_b']
for i in range(224):text.append(' '.join(rnd.choice(parts) for _ in range(1+i%18)))
def wd(f,v):f.write(struct.pack('>I',v))
def st(f,s):b=s.encode();wd(f,len(b));f.write(b)
tok=Tokenizer.from_file(str(A/'tokenizer.json'));tok.enable_truncation(max_length=128);tok.no_padding()
seq=[tok.encode(s).ids for s in text]
with (OUT/'tokens.bin').open('wb') as f:
 wd(f,len(text))
 for s,ids in zip(text,seq):st(f,s);wd(f,len(ids));f.write(struct.pack('>'+str(len(ids))+'I',*ids))
o=ort.SessionOptions();o.intra_op_num_threads=2;o.inter_op_num_threads=1
sess=ort.InferenceSession(str(A/'arm.onnx'),sess_options=o,providers=['CPUExecutionProvider'])
ordered=[(0,1),(1,3),(3,5),(5,8),(8,16),(16,24),(24,32),(32,40)]
with (OUT/'vectors.bin').open('wb') as f:
 wd(f,len(ordered))
 for lo,hi in ordered:
  rows=seq[lo:hi];wd(f,lo);wd(f,hi);ln=max(map(len,rows));ids=np.array([r+[1]*(ln-len(r)) for r in rows],dtype='i8');m=np.array([[1]*len(r)+[0]*(ln-len(r)) for r in rows],dtype='i8')
  h=sess.run(None,dict(input_ids=ids,attention_mask=m,token_type_ids=np.zeros_like(ids)))[0];v=(h*m[:,:,None]).sum(1)/m.sum(1)[:,None];v/=np.linalg.norm(v,axis=1,keepdims=True);f.write(v.astype('>f4').tobytes())
print('reference strings',len(text),'vectors',sum(hi-lo for lo,hi in ordered),'max token count',max(map(len,seq)))
