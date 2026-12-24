"""Compare emulated AArch64 C API + manual pool to x86 host pool. Never compare emulator speed."""
from pathlib import Path
import argparse,json,hashlib,base64
import numpy as np
def main(w,out,gold):
 pairs=[('pr-arm','cortex-a53'),('pr-arm','max_sve_off'),('self-s8','cortex-a53')]
 d=[];raw=(w/'arm-input.bin').read_bytes();bs,sl=np.frombuffer(raw[:16],'<i8').tolist()
 t=np.frombuffer(raw[16:],'<i8').reshape(3,bs,sl)
 for model,cpu in pairs:
  p=w/(model+'-'+cpu+'.f32');v=np.fromfile(p,'<f4').reshape(bs,384)
  host=np.load(w/(model+'.npz'))['probe'];cos=(host*v).sum(1)/(np.linalg.norm(host,axis=1)*np.linalg.norm(v,axis=1))
  log=(w/(model+'-'+cpu+'.log')).read_text();assert 'ELF aarch64 ORT 1.23.2 CPU EP success:' in log
  assert np.isfinite(v).all() and np.max(np.abs(np.linalg.norm(v,axis=1)-1))<1e-4 and min(cos)>.99
  d.append(dict(model=model,cpu_profile=cpu,cosines=cos.tolist(),max_abs=float(np.max(np.abs(host-v))),all_finite=True,shape=list(v.shape),
                ort_guest='1.23.2 Linux AArch64 CPU EP',stdout=log.splitlines()[-1],cpuinfo_warning='Failed to initialize' in log))
  if model=='pr-arm' and cpu=='cortex-a53':
   b64=lambda x:base64.b64encode(x.astype('<f4').tobytes()).decode('ascii')
   obj={'model_sha256':'dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88','tokenizer_sha256':'0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39','text_fixture':'first 4 queries in parity.PAIRS with literal query: prefix','input_ids':t[0].tolist(),'attention_mask':t[1].tolist(),'token_type_ids':t[2].tolist(),'batch':bs,'padded_tokens':sl,'dim':384,'encoding':'base64 row-major IEEE float32 little-endian','x86_ort_golden':b64(host),'linux_aarch64_qemu_golden':b64(v)}
   gold.write_text(json.dumps(obj,indent=1)+'\n')
 out.write_text(json.dumps({'backend':'Linux ORT under QEMU user; NOT Android; NOT a physical ARM timing','cases':d},indent=1)+'\n')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--assets',type=Path,required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('--gold',type=Path,required=True);n=a.parse_args();main(n.assets,n.out,n.gold)
