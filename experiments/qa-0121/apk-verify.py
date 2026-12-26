"""Read-only, offline QA certificate/digest check for APK v2/v3 RSA PKCS1-SHA256.
Does not replace Android's complete apksigner verification or signing lineage check."""
import sys,struct,zipfile,hashlib
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import padding
p=sys.argv[1]
b=open(p,'rb').read();e=b.rfind(b'PK\x05\x06')
assert e>=0 and e+22+struct.unpack_from('<H',b,e+20)[0]==len(b)
cd=struct.unpack_from('<I',b,e+16)[0]
assert b[cd-16:cd]==b'APK Sig Block 42'
sz=struct.unpack_from('<Q',b,cd-24)[0];start=cd-sz-8
assert struct.unpack_from('<Q',b,start)[0]==sz
def lp(buf,pos=0):
 n=struct.unpack_from('<I',buf,pos)[0];end=pos+4+n
 assert end<=len(buf)
 return buf[pos+4:end],end
def seq(buf):
 n=0
 while n<len(buf):
  data,n=lp(buf,n);yield data
def idval(data):
 algo=struct.unpack_from('<I',data)[0];value,end=lp(data,4);assert end==len(data);return algo,value
eocd=bytearray(b[e:]);struct.pack_into('<I',eocd,16,start)
chunks=[]
for part in (memoryview(b)[:start],memoryview(b)[cd:e],eocd):
 for j in range(0,len(part),1048576):
  piece=part[j:j+1048576];h=hashlib.sha256(b'\xa5'+struct.pack('<I',len(piece)));h.update(piece);chunks.append(h.digest())
digest=hashlib.sha256(b'\x5a'+struct.pack('<I',len(chunks))+b''.join(chunks)).digest()
print('APK SHA256',hashlib.sha256(b).hexdigest())
i=start+8;validated=[]
while i<cd-24:
 n=struct.unpack_from('<Q',b,i)[0];typ=struct.unpack_from('<I',b,i+8)[0];v=b[i+12:i+8+n]
 if typ in [0x7109871a,0xf05368c0]:
  signers,end=lp(v);assert end==len(v)
  for signer in seq(signers):
   signed,at=lp(signer)
   if typ==0xf05368c0:at+=8
   sigs,at=lp(signer,at);pub,at=lp(signer,at);assert at==len(signer)
   dig,at=lp(signed);certs,at=lp(signed,at);cert=next(seq(certs))
   cert_obj=x509.load_der_x509_certificate(cert);pk=cert_obj.public_key()
   assert pk.public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)==pub
   digests=dict(idval(x) for x in seq(dig)); signatures=dict(idval(x) for x in seq(sigs))
   assert digests[0x0103]==digest
   pk.verify(signatures[0x0103],signed,padding.PKCS1v15(),hashes.SHA256())
   print('PASS APK scheme',hex(typ),'certificate DER SHA256',hashlib.sha256(cert).hexdigest())
   validated.append(typ)
 i+=8+n
assert set(validated)=={0x7109871a,0xf05368c0}
with zipfile.ZipFile(p) as z:
 assert z.testzip() is None
 ax=z.read('AndroidManifest.xml')
 # AXML string table + start-element attribute typed value.
 u16=lambda i:struct.unpack_from('<H',ax,i)[0]
 u32=lambda i:struct.unpack_from('<I',ax,i)[0]
 pool=[];i=8
 while i<len(ax):
  typ=u16(i);hs=u16(i+2);size=u32(i+4);assert size>=hs>0
  if typ==1:
   count=u32(i+8);flags=u32(i+16);strings=i+u32(i+20)
   def length8(s):
    v=ax[s];return (((v&127)<<8)|ax[s+1],s+2) if v&128 else (v,s+1)
   def length16(s):
    v=u16(s);return (((v&32767)<<16)|u16(s+2),s+4) if v&32768 else (v,s+2)
   for idx in range(count):
    pos=strings+u32(i+hs+4*idx)
    if flags&256:
     _,pos=length8(pos);n,pos=length8(pos);pool.append(ax[pos:pos+n].decode('utf8','replace'))
    else:
     n,pos=length16(pos);pool.append(ax[pos:pos+2*n].decode('utf-16le','replace'))
  elif typ==0x102:
   tag=pool[u32(i+20)];offset=u16(i+24);step=u16(i+26);cnt=u16(i+28)
   if tag in ('manifest','uses-sdk','application'):
    attrs={}
    for k in range(cnt):
     a=i+16+offset+k*step;name=pool[u32(a+4)];raw=u32(a+8);dt=ax[a+15];data=u32(a+16)
     attrs[name]=pool[raw] if raw!=0xffffffff else pool[data] if dt==3 else data
    print(tag,{k:v for k,v in attrs.items() if k in ['package','versionName','versionCode','minSdkVersion','targetSdkVersion','allowBackup','debuggable','extractNativeLibs']})
  i+=size
