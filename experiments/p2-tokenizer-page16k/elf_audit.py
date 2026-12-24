"""Read-only packaging check for ELF64 little-endian Android arm64 load segments and APK delivery."""
import argparse,struct,zipfile,hashlib,sys,json
from pathlib import Path
def audit(d):
 if d[:6]!=b'\x7fELF\x02\x01' or struct.unpack_from('<H',d,18)[0]!=183:raise ValueError('expected little-endian AArch64 ELF64')
 phoff=struct.unpack_from('<Q',d,32)[0];sz,n=struct.unpack_from('<HH',d,54)
 assert sz>=56 and 0<n<=128 and phoff+sz*n<=len(d)
 seg=[]
 for i in range(n):
  kind,flags,off,vaddr,_,_,_,align=struct.unpack_from('<IIQQQQQQ',d,phoff+sz*i)
  if kind==1:seg.append(dict(align=hex(align),congruent16K=off%16384==vaddr%16384,ok=align>=16384 and off%16384==vaddr%16384))
 return dict(sha256=hashlib.sha256(d).hexdigest(),size=len(d),segments=seg,ok=bool(seg) and all(s['ok'] for s in seg))
def main():
 p=argparse.ArgumentParser();p.add_argument('file',type=Path);a=p.parse_args()
 if a.file.suffix=='.so': results={a.file.name:audit(a.file.read_bytes())}
 else:
  with zipfile.ZipFile(a.file) as z:
   names=[x for x in z.namelist() if x.startswith('lib/') and x.endswith('.so')]
   if not names or any(not k.startswith('lib/arm64-v8a/') for k in names):raise ValueError('unexpected ABI')
   results={n:audit(z.read(n)) for n in names}
 print(json.dumps(results,indent=2));return 0 if all(r['ok'] for r in results.values()) else 1
if __name__=='__main__':sys.exit(main())
