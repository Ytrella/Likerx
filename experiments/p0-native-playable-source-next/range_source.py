"""Test transport only: numeric IPv4 loopback; no configurable host, cookies, redirects, web discovery, or URL inputs."""
import hashlib,http.client,re,threading
from email.utils import parsedate_to_datetime
from dataclasses import dataclass
STEP=256 # tiny laboratory block to force multiple HTTP transactions
class Refusal(Exception):pass
def stop(s):raise Refusal(s)
def exact_id(s):return type(s) is str and re.fullmatch('[1-9][0-9]{0,18}',s) is not None and int(s)<=9223372036854775807
@dataclass(frozen=True)
class Grant:
 pid:str;issuer:str;gen:int;allow:bool;rights_exp:int;url_exp:int;size:int;etag:str;path:str;chunks:tuple
class Provider:
 def __init__(self,port,clock):
  if type(port) is not int or not 0<port<65536:stop('BAD_CATALOG')
  self.port=port;self.clock=clock;self.floor=0;self.entries={};self.pause=0;self.manual=False;self.lock=threading.RLock()
 def register(self,g):
  # Trusted local publisher fixture only; NEVER expose this as JS or read receipts from a downloaded manifest.
  if not exact_id(g.pid) or g.issuer!='creator-registry:v1' or g.path!='/own-silent-asset' or type(g.allow) is not bool or any(type(i) is not int for i in (g.url_exp,g.rights_exp,g.size,g.gen)) or not (0<g.size<=2**20 and g.gen>0 and g.rights_exp>0 and g.url_exp>0) or re.fullmatch('"[A-Za-z0-9_.-]{1,60}"',g.etag) is None or type(g.chunks) is not tuple or len(g.chunks)!=(g.size+STEP-1)//STEP or any(type(x) is not bytes or len(x)!=32 for x in g.chunks):stop('BAD_CATALOG')
  with self.lock:self.entries[g.pid]=g
 def now(self):
  t=self.clock()
  if type(t) is not int or t<=0:stop('TIME_UNKNOWN')
  self.floor=max(self.floor,t);return self.floor
 def gate(self,pid,expected=None):
  with self.lock:
   if not exact_id(pid):stop('INVALID_ID')
   t=self.now()
   if self.manual or t<self.pause:stop('RATE_PAUSED')
   g=self.entries.get(pid)
   if g is None:stop('NO_SOURCE')
   if not g.allow:stop('DENIED')
   if t>=g.rights_exp:stop('RIGHTS_EXPIRED')
   if t>=g.url_exp:stop('SOURCE_EXPIRED')
   if expected is not None and expected!=g:stop('STALE')
   return g
 def rate(self,header):
  with self.lock:
   if header and re.fullmatch('[0-9]{1,9}',header) and int(header)>0:self.pause=max(self.pause,self.now()+int(header))
   else:
    try:
     if not header or len(header)>80:raise ValueError()
     date=parsedate_to_datetime(header)
     if date is None or date.tzinfo is None:raise ValueError()
     target=int(date.timestamp())
     if target<=self.now():raise ValueError()
     self.pause=max(self.pause,target)
    except (ValueError,TypeError,OverflowError,OSError):self.manual=True # no blind retry loop for unusable delays
  stop('RATE_PAUSED')
 def open(self,pid):return Lease(self,self.gate(pid))
 def block(self,g,idx):
  self.gate(g.pid,g);a=idx*STEP;b=min(g.size,a+STEP)-1;n=b-a+1
  c=http.client.HTTPConnection('127.0.0.1',self.port,timeout=2)
  try:
   c.request('GET',g.path,headers={'Range':f'bytes={a}-{b}','Accept-Encoding':'identity','If-Match':g.etag})
   with c.getresponse() as r:
    if r.status==429:self.rate(r.getheader('Retry-After'))
    if 300<=r.status<400:stop('REDIRECT_BLOCKED')
    if r.status in (401,403):stop('ACCESS_DENIED')
    if r.status in (404,410):stop('UNAVAILABLE')
    if r.status==412:stop('VERSION_CHANGED')
    if r.status==416:stop('RANGE_UNSATISFIABLE')
    if r.status!=206:stop('RANGE_UNSUPPORTED' if r.status==200 else 'UPSTREAM_ERROR')
    def one(k,code,optional=False):
     v=r.headers.get_all(k,[])
     if not v and optional:return None
     if len(v)!=1:stop(code)
     return v[0]
    if one('Content-Type','MIME').strip().lower()!='video/mp4':stop('MIME')
    if (one('Content-Encoding','ENCODING',True) or 'identity').lower()!='identity' or r.headers.get_all('Transfer-Encoding',[]):stop('ENCODING')
    if one('ETag','VERSION_CHANGED')!=g.etag:stop('VERSION_CHANGED')
    if one('Content-Range','WRONG_RANGE')!=f'bytes {a}-{b}/{g.size}':stop('WRONG_RANGE')
    if one('Content-Length','LENGTH')!=str(n):stop('LENGTH')
    data=r.read(n)
    if len(data)!=n:stop('TRUNCATED')
    if hashlib.sha256(data).digest()!=g.chunks[idx]:stop('INTEGRITY')
    self.gate(g.pid,g);return data
  except http.client.IncompleteRead:stop('TRUNCATED')
  except (OSError,http.client.HTTPException):stop('TRANSPORT')
  finally:c.close()
class Lease:
 def __init__(self,p,g):self.p=p;self.g=g;self.idx=-1;self.data=b'';self.closed=False
 def close(self):self.closed=True;self.data=b'';self.idx=-1
 def __enter__(self):return self
 def __exit__(self,*ex):self.close()
 def read_at(self,pos,n):
  if self.closed:stop('CLOSED')
  self.p.gate(self.g.pid,self.g)
  if type(pos) is not int or type(n) is not int or not (0<=n<=65536 and 0<=pos<=self.g.size and pos+n<=self.g.size):stop('BAD_RANGE')
  out=bytearray()
  while len(out)<n:
   off=pos+len(out);i=off//STEP
   if self.idx!=i:self.data=self.p.block(self.g,i);self.idx=i
   start=off%STEP;out+=self.data[start:start+n-len(out)]
  self.p.gate(self.g.pid,self.g);return bytes(out)
