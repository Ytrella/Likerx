"""Public licensed sign-photo crop benchmark. No full PP-OCR detector; recognition only."""
import os
os.environ['OMP_THREAD_LIMIT']='1'
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import json,time,subprocess,tempfile,resource,statistics,math,hashlib,yaml
from PIL import Image,ImageOps,ImageFilter
import numpy as np
import onnxruntime as ort
ROOT=Path(__file__).resolve().parent; A=ROOT/'assets'
TESS=ROOT.parent/'p2-ocr-bench'/'tessdata'
EXPECTED={
'exit.jpg':'df658f5311ee20258f3882165ad765983c0ab304f23f4bbe4aa01659dd72632a','stop.jpg':'27f67660b597d82ed8ac1c7882a008265fd86e64c3f17b44b20c6519997f21ca','metro.jpg':'dc5dbd830a993f15f2f3293f51c3e88ef40fd8f258b8bdb5d339c71abb8e7563','mixed.jpg':'a1d5494920d0a569560d8e4e1c0ab37e23ffd9459cbfd22bcba52b56ca52813d','english.jpg':'91f545a1b54093d19074f74a3ef11a3a60a8ae907a942b4512e3b2d5fe493622','inference.onnx':'b3018ef2b09a0250b6e0c8e871c927098363e5fd4df890cc68e8358eb0aaf1bd','inference.yml':'025039bac23eb4a308efcefa4d58eab3af440767815c6ba6938468bf6353ee5a'}
def crop(n,b):
 im=Image.open(A/(n+'.jpg')).convert('RGB');w,h=im.size
 return im.crop(tuple(round(v*(w if i%2==0 else h)) for i,v in enumerate(b)))
def quad(n,base,points,size):
 im=crop(n,base);w,h=im.size
 return im.transform(size,Image.Transform.QUAD,tuple(round(v*(w if i%2==0 else h)) for i,v in enumerate(points)),Image.Resampling.BICUBIC)
# Labels and crops fixed from visual inspection before inference. No source-specific tuning after results.
def fixtures():
 base=(.39,.17,.74,.38)
 data=[('ru_exit','ru','ВЫХОД',crop('exit',(.61,.07,.95,.25))),
 ('en_caution','en','CAUTION',crop('english',(.372,.21,.895,.355))),
 ('en_fire','en','FIRE EXIT',crop('english',(.438,.410,.837,.525))),
 ('en_block','en','DO NOT BLOCK',crop('english',(.36,.55,.904,.69))),
 ('mix_ru','ru','ВРАДИМ',quad('mixed',base,(90/751,335/600,90/751,397/600,304/751,350/600,304/751,290/600),(430,120))),
 ('mix_en','en','VERADIM st.',quad('mixed',base,(110/751,385/600,125/751,480/600,650/751,380/600,635/751,296/600),(850,150)))]
 items=[]
 for n,l,t,im in data:
  items.append((n,l,t,im))
  items.append((n+'_22px',l,t,im.resize((max(10,round(im.width*22/im.height)),22),Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(.35))))
 items += [('sky','blank','',crop('metro',(.04,.04,.35,.30))),('wall','blank','',crop('exit',(.20,.42,.46,.88))),
 ('night_stacked','vertical','СТОП',crop('stop',(.465,.375,.53,.56))),('day_stacked','vertical','ПЕРЕХОД',crop('metro',(.44,.40,.56,.85)))]
 return items
def norm(s):return ''.join(ch.casefold() for ch in s if ch.isalnum())
def edit(a,b):
 r=list(range(len(b)+1))
 for i,x in enumerate(a,1):
  p=[i]
  for j,y in enumerate(b,1):p.append(min(p[-1]+1,r[j]+1,r[j-1]+(x!=y)))
  r=p
 return r[-1]
def tess(im):
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)/'roi.png';im.save(p)
  st=time.perf_counter();r=subprocess.run(['tesseract',str(p),'stdout','--tessdata-dir',str(TESS),'-l','rus+eng','--psm','6'],capture_output=True,check=True)
  return r.stdout.decode().strip(),1000*(time.perf_counter()-st),None
def paddle_setup():
 cfg=yaml.safe_load((A/'inference.yml').read_text()); chars=['']+cfg['PostProcess']['character_dict']+[' ']
 o=ort.SessionOptions();o.intra_op_num_threads=1;o.inter_op_num_threads=1;o.log_severity_level=3
 st=time.perf_counter();s=ort.InferenceSession(str(A/'inference.onnx'),o,providers=['CPUExecutionProvider']);load=1000*(time.perf_counter()-st)
 def rec(im):
  st=time.perf_counter();width=min(320,max(1,math.ceil(48*im.width/im.height)));a=np.asarray(im.resize((width,48),Image.Resampling.BILINEAR),dtype=np.float32)[:,:,::-1]
  x=np.zeros((1,3,48,320),np.float32);x[0,:,:,:width]=(a/127.5-1).transpose(2,0,1)
  y=s.run(None,{s.get_inputs()[0].name:x})[0][0]; assert y.shape[-1]==len(chars)
  ids=y.argmax(axis=1);keep=[i for i,k in enumerate(ids) if k and (i==0 or k!=ids[i-1])]
  return ''.join(chars[ids[i]] for i in keep),1000*(time.perf_counter()-st),float(np.mean([y[i,ids[i]] for i in keep])) if keep else None
 return rec,load
def run(rec):
 rows=[]
 for n,lang,truth,im in fixtures():
  t,ms,score=rec(im);rows.append(dict(name=n,lang=lang,truth=truth,prediction=t,errors=edit(norm(truth),norm(t)),chars=len(norm(truth)),ms=ms,score=score))
 regular=[r for r in rows if r['lang'] in ('ru','en')]
 def agg(rs):return dict(n=len(rs),exact=sum(r['errors']==0 for r in rs),cer=sum(r['errors'] for r in rs)/max(1,sum(r['chars'] for r in rs)),p50_ms=statistics.median(r['ms'] for r in rs))
 return dict(regular=agg(regular),normal=agg([r for r in regular if not r['name'].endswith('22px')]),low=agg([r for r in regular if r['name'].endswith('22px')]),by_lang={l:agg([r for r in regular if r['lang']==l]) for l in ['ru','en']},blank_false=sum(bool(norm(r['prediction'])) for r in rows if r['lang']=='blank'),vertical_exact=sum(r['errors']==0 for r in rows if r['lang']=='vertical'),rows=rows)
if __name__=='__main__':
 for n,h in EXPECTED.items(): assert hashlib.sha256((A/n).read_bytes()).hexdigest()==h,n
 x=run(tess);x['rss_child_peak_mib']=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1024
 p,load=paddle_setup();y=run(p);y['load_ms']=load;y['rss_process_peak_mib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
 print(json.dumps({'tesseract':x,'paddle_onnx_rec':y},ensure_ascii=False,indent=2))
