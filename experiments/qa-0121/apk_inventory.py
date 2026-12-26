"""Offline inspection of APK DEX type closure and native ABI/page alignment.
Missing reference != reachable crash: treat each unresolved type as investigation lead."""
import collections,hashlib,pathlib,re,struct,subprocess,sys,tempfile,zipfile
p=pathlib.Path(sys.argv[1])
with zipfile.ZipFile(p) as z:
 types=set();defs=set();methods=set();fields=set()
 for n in z.namelist():
  if not re.fullmatch(r'classes\d*\.dex',n):continue
  d=z.read(n);u=lambda a:struct.unpack_from('<I',d,a)[0];h=lambda a:struct.unpack_from('<H',d,a)[0]
  def s(i):
   a=u(u(60)+4*i)
   while d[a]&128:a+=1
   return d[a+1:d.index(b'\0',a)].decode('utf-8','replace')
  def t(i):return s(u(u(68)+4*i))
  types.update(t(i).lstrip('[') for i in range(u(64)))
  defs.update(t(u(u(100)+i*32)) for i in range(u(96)))
  for i in range(u(88)):
   a=u(92)+i*8;methods.add((t(h(a)),s(u(a+4))))
  for i in range(u(80)):
   a=u(84)+i*8;fields.add((t(h(a)),s(u(a+4))))
 prefix=('Ljava/','Ljavax/','Landroid/','Ldalvik/','Lorg/json/','Lorg/xml/','Lorg/w3c/','Lsun/','Ljdk/','Llibcore/')
 missing=sorted(t for t in types-defs if t.startswith('L') and t.endswith(';') and not t.startswith(prefix))
 print('definitions',len(defs),'non-platform unresolved type references',len(missing))
 for t in missing:
  print(t, 'methods', sorted(m for c,m in methods if c==t),'fields',sorted(f for c,f in fields if c==t))
 print('CircularIntArray defined:', 'Landroidx/collection/CircularIntArray;' in defs)
 with tempfile.TemporaryDirectory() as td:
  for n in z.namelist():
   if n.startswith('lib/') and n.endswith('.so'):
    f=pathlib.Path(td)/pathlib.Path(n).name;f.write_bytes(z.read(n))
    dyn=subprocess.check_output(['readelf','-d',str(f)],text=True)
    ph=subprocess.check_output(['readelf','-Wl',str(f)],text=True)
    print(n,'NEEDED',re.findall(r'Shared library: \[([^\]]+)\]',dyn),'PT_LOAD ALIGN',[x.split()[-1] for x in ph.splitlines() if x.strip().startswith('LOAD')])
 for n in ['assets/ai/model_qint8_arm64.onnx','assets/ai/tokenizer.json','assets/ai/tessdata/rus.traineddata','assets/ai/tessdata/eng.traineddata']:
  print(n,z.getinfo(n).file_size,hashlib.sha256(z.read(n)).hexdigest())
