"""Verify actual manifest/DEX definitions, offline assets and ABI, not just build sources."""
import sys,subprocess,struct,zipfile,re,hashlib,pathlib
apk,tools,sql=sys.argv[1:]
m=subprocess.check_output([str(pathlib.Path(tools)/'aapt2'),'dump','xmltree',apk,'--file','AndroidManifest.xml'],text=True)
a=subprocess.check_output([str(pathlib.Path(tools)/'aapt2'),'dump','permissions',apk],text=True)
assert re.findall(r"uses-permission: name='([^']+)'",a)==['android.permission.RECEIVE_BOOT_COMPLETED'],a
assert 'lab.connect.realqueue' in m and 'android.permission.BIND_JOB_SERVICE' in m and 'android.intent.category.LAUNCHER' in m
with zipfile.ZipFile(apk) as z:
 names=set(z.namelist()); assert not any(n.endswith('.onnx') for n in names)
 libs={n for n in names if n.endswith('.so')};assert libs=={'lib/arm64-v8a/'+x for x in ['libonnxruntime.so','libonnxruntime4j_jni.so','libc++_shared.so','libdjl_tokenizer.so']},libs
 assert z.read('assets/queue.properties')==pathlib.Path(sql).read_bytes(); assert hashlib.sha256(z.read('assets/tokenizer.json')).hexdigest()=='2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8'
 assert sum(n.startswith('assets/notices/') and n.endswith('.txt') for n in names)>=7
 for name in sorted(libs):
  elf=z.read(name);assert elf[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<H',elf,18)[0]==183
  phoff=struct.unpack_from('<Q',elf,32)[0];size,n=struct.unpack_from('<HH',elf,54);align=[struct.unpack_from('<Q',elf,phoff+i*size+48)[0] for i in range(n) if struct.unpack_from('<I',elf,phoff+i*size)[0]==1]
  if name.endswith('/libdjl_tokenizer.so'): assert min(align)==4096
  print(name,'min PT_LOAD align',min(align))
 b=z.read('classes.dex')
 u=lambda o:struct.unpack_from('<I',b,o)[0]
 def string(i):
  p=u(u(60)+4*i)
  while b[p]&128:p+=1
  p+=1;return b[p:b.index(0,p)].decode('utf8','replace')
 types=[string(u(u(68)+i*4)) for i in range(u(64))];defs={types[u(u(100)+i*32)] for i in range(u(96))}
 for key in ['lab/connect/realqueue/Lab','lab/connect/realqueue/ChargingJob','lab/connect/realqueue/Runner','lab/likerx/tok/LocalEncoder','lab/likerx/tok/LocalTokenizer','ai/onnxruntime/OrtSession','ai/djl/huggingface/tokenizers/jni/TokenizersLibrary']:
  assert 'L'+key+';' in defs,key
 assert not any('FixtureEncoder' in s or 'TextLab' in s for s in defs)
 for tag,cls in [('activity','Lab'),('service','ChargingJob')]:
  assert re.search(r'E: '+tag+r' \(line=\d+\)\s+A: [^\n]*?android:name\([^)]*\)="(?:lab\.connect\.realqueue\.|\.)'+cls+'"',m)
print("PASS offline manifest, DEX launcher+job+real runtimes, no fixture fallback, exact SQL & tokenizer, 4 ARM64 native libs, notices, no graph.")
