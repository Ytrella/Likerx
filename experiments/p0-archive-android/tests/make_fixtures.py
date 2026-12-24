"""Make only a known synthetic fixture pack; output dir must contain no other files."""
import hashlib,io,pathlib,sys,zipfile

def archive(mark):
 out=io.BytesIO();info=zipfile.ZipInfo('fixture.json',(2020,1,1,0,0,0));info.compress_type=zipfile.ZIP_STORED
 with zipfile.ZipFile(out,'w') as z:z.writestr(info,b'{"fixture":"LX_INBOX_'+mark.encode()+b'"}')
 return out.getvalue()

def fixtures():
 a,b=archive('A'),archive('B');return {'LX-A.zip':a,'LX-A-copy.zip':a,'LX-B.zip':b,'LX-partial.zip':a[:-12],'LX-bad-crc.zip':a.replace(b'LX_INBOX_A',b'LX_INBOX_Z',1)}
if __name__=='__main__':
 d=pathlib.Path(sys.argv[1]);d.mkdir(parents=True,exist_ok=True)
 if any(d.iterdir()):raise SystemExit('use empty fixture directory')
 for n,data in fixtures().items(): (d/n).write_bytes(data);print(n,len(data),hashlib.sha256(data).hexdigest())
