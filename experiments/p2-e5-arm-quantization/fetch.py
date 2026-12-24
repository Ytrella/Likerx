"""Prepare pinned public E5 (MIT) weights, never in the source repository."""
from pathlib import Path
import argparse,hashlib,shutil,urllib.request as u
MAIN='614241f622f53c4eeff9890bdc4f31cfecc418b3'; PR='d1d99a1efae6779390caba937d92c54b5bc70e51'
SAME='dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88'
PINS={'fp32.onnx':(MAIN,'onnx/model.onnx','ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665'),
'pr-arm.onnx':(PR,'onnx/model_qint8_arm64.onnx',SAME),'main-vnni.onnx':(MAIN,'onnx/model_qint8_avx512_vnni.onnx',SAME),
'tokenizer.json':(MAIN,'onnx/tokenizer.json','0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39')}
def main(p):
 if p.resolve().is_relative_to(Path(__file__).resolve().parent):raise ValueError('choose external scratch')
 p.mkdir(exist_ok=True,parents=True)
 for name,(rev,rel,expected) in PINS.items():
  f=p/name
  if not f.exists():
   with u.urlopen('https://huggingface.co/intfloat/multilingual-e5-small/resolve/'+rev+'/'+rel,timeout=120) as src,f.open('wb') as out:shutil.copyfileobj(src,out,1<<20)
  with f.open('rb') as r:
   if hashlib.file_digest(r,'sha256').hexdigest()!=expected:raise ValueError('mismatched '+name)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--assets',type=Path,required=True);main(a.parse_args().assets)
