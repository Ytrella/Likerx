"""Real HTTP only on numeric loopback to two ephemeral servers we own. No TikTok requests."""
import dataclasses,hashlib,http.server,json,pathlib,re,subprocess,tempfile,threading,unittest
from range_source import Provider,Grant,Refusal,STEP
PID='9007199254740993'
class State:pass
class Origin(http.server.BaseHTTPRequestHandler):
 def log_message(self,*_):pass
 def do_GET(self):
  s=self.server.state;s.queries+=1
  if self.server.sentinel:
   self.send_response(404);self.end_headers();return
  if self.path!='/own-silent-asset' or self.headers.get('Cookie') or self.headers.get('Authorization'):
   self.send_response(400);self.end_headers();return
  a,b=map(int,self.headers['Range'].removeprefix('bytes=').split('-'));s.ranges.append((a,b))
  assert self.headers['Accept-Encoding']=='identity' and self.headers['If-Match']=='"v1"'
  mode=s.mode;size=len(s.blob)
  if mode in ('redirect','429','403','404','410','412','416','503'):
   self.send_response(302 if mode=='redirect' else int(mode))
   if mode=='redirect':self.send_header('Location',s.redirect)
   if mode=='429':self.send_header('Retry-After',s.retry_after)
   self.send_header('Content-Length','0');self.end_headers();return
  data=s.blob[a:b+1];etag='"v1"'
  if mode=='corrupt':data=bytes([data[0]^1])+data[1:]
  if mode=='etag':etag='"v2"'
  if mode=='weak':etag='W/"v1"'
  self.send_response(200 if mode=='full' else 206)
  self.send_header('Content-Type',{'html':'text/html','playlist':'application/vnd.apple.mpegurl'}.get(mode,'video/mp4'))
  if mode=='encoding':self.send_header('Content-Encoding','gzip')
  if mode!='missing-range':self.send_header('Content-Range',f'bytes {a+(mode=="range")}-{b}/{size+(mode=="size")}')
  self.send_header('ETag',etag)
  self.send_header('Content-Length',str(len(data)+(1 if mode=='len' else 0)));self.end_headers()
  if s.before_body:s.before_body()
  try:self.wfile.write(data[:-4] if mode=='truncated' else data)
  except OSError:pass
def server(st,sentinel=False):
 x=http.server.ThreadingHTTPServer(('127.0.0.1',0),Origin);x.state=st;x.sentinel=sentinel
 t=threading.Thread(target=x.serve_forever,daemon=True);t.start();return x,t
class Test(unittest.TestCase):
 @classmethod
 def setUpClass(k):
  with tempfile.TemporaryDirectory() as d:
   f=pathlib.Path(d)/'signal.mp4';subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-f','lavfi','-i','color=black:size=64x48:rate=4','-t','2','-an','-c:v','libx264','-threads','1','-pix_fmt','yuv420p','-movflags','+faststart',str(f)],check=True);k.blob=f.read_bytes()
  k.s=State();k.s.blob=k.blob;k.z=State();k.z.queries=0;k.origin,k.t=server(k.s);k.sentinel,k.st=server(k.z,True);k.port=k.origin.server_port;k.s.redirect=f'http://127.0.0.1:{k.sentinel.server_port}/no'
 @classmethod
 def tearDownClass(k):
  for x,t in [(k.origin,k.t),(k.sentinel,k.st)]:x.shutdown();x.server_close();t.join()
 def setUp(self):
  self.s.mode='ok';self.s.before_body=None;self.s.retry_after='9';self.s.queries=0;self.s.ranges=[];self.z.queries=0;self.clock=[100]
  self.g=Grant(PID,'creator-registry:v1',1,True,200,150,len(self.blob),'"v1"','/own-silent-asset',tuple(hashlib.sha256(self.blob[i:i+STEP]).digest() for i in range(0,len(self.blob),STEP)))
  self.p=Provider(self.port,lambda:self.clock[0]);self.p.register(self.g)
 def deny(self,r,fn):
  with self.assertRaises(Refusal) as e:fn()
  self.assertEqual(e.exception.args[0],r)
 def test_sparse_seek_without_whole_download(self):
  with self.p.open(PID) as h:
   self.assertEqual(h.read_at(len(self.blob)-12,12),self.blob[-12:]);self.assertEqual(h.read_at(0,20),self.blob[:20]);self.assertEqual(h.read_at(3,7),self.blob[3:10])
  self.assertEqual(len(self.s.ranges),2);n=sum(b-a+1 for a,b in self.s.ranges);self.assertLess(n,len(self.blob));print('seek: whole',len(self.blob),'range payload bytes',n,'requests',len(self.s.ranges))
 def test_decode_from_verified_ranges(self):
  with self.p.open(PID) as h:
   out=b''.join(h.read_at(i,min(49,len(self.blob)-i)) for i in range(0,len(self.blob),49))
  self.assertEqual(out,self.blob)
  run=lambda cmd:subprocess.run(cmd,input=out,check=True,capture_output=True).stdout
  ss=json.loads(run(['ffprobe','-v','error','-protocol_whitelist','pipe','-show_entries','stream=codec_type,codec_name,width,height,nb_frames','-of','json','pipe:0']))['streams'];self.assertEqual(ss,[dict(codec_name='h264',codec_type='video',width=64,height=48,nb_frames='8')])
  frames=run(['ffmpeg','-nostdin','-v','error','-protocol_whitelist','pipe','-i','pipe:0','-map','0:v:0','-an','-threads','1','-f','framehash','pipe:1']);self.assertEqual(sum(x.startswith(b'0,') for x in frames.splitlines()),8)
  print('actual: 1 owned technical container, H264 64x48, 8 decoded frames, 0 audio, ranges',len(self.s.ranges))
 def test_known_id_is_not_authorization(self):
  for i,code in [(PID+'1','NO_SOURCE'),(int(PID),'INVALID_ID'),('https://example.invalid/watch','INVALID_ID')]:self.deny(code,lambda:self.p.open(i))
  self.p.register(dataclasses.replace(self.g,allow=False));self.deny('DENIED',lambda:self.p.open(PID));self.assertEqual(self.s.queries,0)
 def test_redirect_not_followed(self):
  self.s.mode='redirect'
  with self.p.open(PID) as h:self.deny('REDIRECT_BLOCKED',lambda:h.read_at(0,8))
  self.assertEqual(self.z.queries,0);self.assertEqual(self.s.queries,1)
 def test_bad_status_and_representation(self):
  for m,c in [('full','RANGE_UNSUPPORTED'),('range','WRONG_RANGE'),('size','WRONG_RANGE'),('missing-range','WRONG_RANGE'),('etag','VERSION_CHANGED'),('weak','VERSION_CHANGED'),('encoding','ENCODING'),('html','MIME'),('playlist','MIME'),('len','LENGTH'),('truncated','TRUNCATED'),('corrupt','INTEGRITY'),('403','ACCESS_DENIED'),('404','UNAVAILABLE'),('410','UNAVAILABLE'),('412','VERSION_CHANGED'),('416','RANGE_UNSATISFIABLE'),('503','UPSTREAM_ERROR')]:
   with self.subTest(m=m):
    self.s.mode=m
    with self.p.open(PID) as h:self.deny(c,lambda:h.read_at(0,9))
 def test_expired_source_and_distinct_rights(self):
  with self.p.open(PID) as h:
   h.read_at(0,1);self.clock[0]=150;self.deny('SOURCE_EXPIRED',lambda:h.read_at(0,1));self.assertEqual(self.s.queries,1)
  self.p.register(dataclasses.replace(self.g,gen=2,url_exp=250))
  with self.p.open(PID) as renewed:
   renewed.read_at(0,1);self.clock[0]=200;self.deny('RIGHTS_EXPIRED',lambda:renewed.read_at(1,1))
 def test_revoked_cached_range(self):
  with self.p.open(PID) as h:
   h.read_at(0,1);self.p.register(dataclasses.replace(self.g,gen=2,allow=False));self.deny('DENIED',lambda:h.read_at(1,1));self.assertEqual(self.s.queries,1)
 def test_replaced_lease_and_clock_regression(self):
  with self.p.open(PID) as h:
   self.p.register(dataclasses.replace(self.g,gen=2));self.deny('STALE',lambda:h.read_at(0,1))
  self.clock[0]=151;self.deny('SOURCE_EXPIRED',lambda:self.p.open(PID));self.clock[0]=120;self.deny('SOURCE_EXPIRED',lambda:self.p.open(PID))
 def test_source_not_endpoint_or_external_url(self):
  for k in ['https://example.invalid/x','//host/x','/other','/own-silent-asset?secret=x']:self.deny('BAD_CATALOG',lambda:self.p.register(dataclasses.replace(self.g,path=k)))
  self.assertEqual(self.s.queries,0)
 def test_429_stops_all_new_work(self):
  self.s.mode='429'
  with self.p.open(PID) as h:self.deny('RATE_PAUSED',lambda:h.read_at(0,1))
  self.clock[0]=108;self.deny('RATE_PAUSED',lambda:self.p.open(PID));self.assertEqual(self.s.queries,1)
  self.clock[0]=109;self.s.mode='ok'
  with self.p.open(PID) as h:self.assertEqual(h.read_at(0,1),self.blob[:1])
 def test_unusable_retry_after_needs_manual_clear(self):
  self.s.mode='429';self.s.retry_after='bad'
  with self.p.open(PID) as h:self.deny('RATE_PAUSED',lambda:h.read_at(0,1))
  self.clock[0]=100000;self.deny('RATE_PAUSED',lambda:self.p.open(PID));self.assertEqual(self.s.queries,1)
 def test_retry_after_http_date(self):
  from email.utils import formatdate
  self.s.mode='429';self.s.retry_after=formatdate(145,usegmt=True)
  with self.p.open(PID) as h:self.deny('RATE_PAUSED',lambda:h.read_at(0,2))
  self.clock[0]=144;self.deny('RATE_PAUSED',lambda:self.p.open(PID))
  self.clock[0]=145;self.s.mode='ok'
  with self.p.open(PID) as h:self.assertEqual(h.read_at(0,2),self.blob[:2])
 def test_revoke_while_transport_sends(self):
  self.s.before_body=lambda:self.p.register(dataclasses.replace(self.g,gen=2,allow=False))
  with self.p.open(PID) as h:self.deny('DENIED',lambda:h.read_at(0,8))
 def test_lying_mime_and_valid_hash_are_not_a_container(self):
  fake=b'<!DOCTYPE html><title>not a video</title>';old=self.s.blob
  try:
   self.s.blob=fake;self.p.register(dataclasses.replace(self.g,size=len(fake),chunks=(hashlib.sha256(fake).digest(),)))
   with self.p.open(PID) as h:verified=h.read_at(0,len(fake))
   q=subprocess.run(['ffprobe','-loglevel','error','-protocol_whitelist','pipe','-f','mov','-show_entries','stream=codec_type','pipe:0'],input=verified,capture_output=True)
   self.assertNotEqual(q.returncode,0)
  finally:self.s.blob=old
 def test_bounds_and_eof(self):
  with self.p.open(PID) as h:
   self.assertEqual(h.read_at(len(self.blob),0),b'')
   for o,n in [(-1,1),(0,-1),(len(self.blob),2),(0,65537)]:self.deny('BAD_RANGE',lambda:h.read_at(o,n))
  self.assertEqual(self.s.queries,0)
if __name__=='__main__':unittest.main(verbosity=2)
