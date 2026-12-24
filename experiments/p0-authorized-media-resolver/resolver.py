"""Isolated local Linux policy experiment; no HTTP, scraper, decoder, or TikTok client.
Receipt authority seeded only by the test's independent local broker, NEVER by imported JSON.
Public API parses only candidate (ID, opaque local key); successful byte lease is not proof of rights."""
from dataclasses import dataclass,replace as dc_replace
import hashlib,json,os,re,stat,threading
MAX_SIZE=16*1024*1024; MAX_UNIQUE=1000; MAX_ASSOC=2000; MAX_JSON=160000
ID=re.compile(r'[1-9][0-9]{0,18}\Z'); KEY=re.compile(r'a[0-9a-f]{8}\Z')
class Block(Exception):pass
def fail(s):raise Block(s)
def valid_id(v):return type(v) is str and ID.fullmatch(v) is not None and int(v)<=9223372036854775807
def valid_key(k):return type(k) is str and KEY.fullmatch(k) is not None
def exact(pairs):
 d={}
 for k,v in pairs:
  if k in d:fail('BAD_MANIFEST')
  d[k]=v
 return d
def parse(raw):
 if type(raw) is not bytes or len(raw)>MAX_JSON:fail('BAD_MANIFEST')
 try:obj=json.loads(raw.decode('utf8'),object_pairs_hook=exact)
 except (UnicodeError,ValueError,RecursionError):fail('BAD_MANIFEST')
 if type(obj) is not dict or set(obj)!={'v','items'} or type(obj['v']) is not int or obj['v']!=1 or type(obj['items']) is not list or len(obj['items'])>MAX_ASSOC:fail('BAD_MANIFEST')
 d={}
 for e in obj['items']:
  if type(e) is not dict or set(e)!={'id','key'} or not valid_id(e['id']) or not valid_key(e['key']):fail('BAD_MANIFEST')
  d.setdefault(e['id'],set()).add(e['key'])
  if len(d)>MAX_UNIQUE:fail('BAD_MANIFEST')
 return d
@dataclass(frozen=True)
class Receipt:
 id:str;key:str;sha:str;size:int;kind:str;rev:int;play:bool;stage:bool;until:int|None
 require_live:bool;remote:str;local_grant:bool
class Lease:
 def __init__(self,b,r,data):self.b=b;self.r=r;self._data=data;self.pos=0
 def _check(self):
  if self._data is None:fail('CLOSED')
  try:
   r=self.b._policy(self.r.id,{self.r.key})
   if r.rev!=self.r.rev:fail('STALE_LEASE')
  except Block:
   self.close();raise
 def read(self,n):
  with self.b.lock:
   self._check()
   if type(n) is not int or n<0 or n>65536:fail('BAD_READ')
   data=self._data[self.pos:self.pos+n];self.pos+=len(data);return data
 def seek(self,pos):
  with self.b.lock:
   self._check()
   if type(pos) is not int or pos<0 or pos>len(self._data):fail('BAD_READ')
   self.pos=pos
 def close(self):
  with self.b.lock:
   self._data=None
   if self.b.active is self:self.b.active=None
 def __enter__(self):return self
 def __exit__(self,*exc):self.close()
class Broker:
 def __init__(self,root,clock):
  self.fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);self.clock=clock;self.high=0;self.catalog={};self.revoked=set();self.lock=threading.RLock();self.opens=0;self.active=None;self.preparing=False;self.counter=0
 def replace(self,r):
  # Privileged local test-only setup. Wrapping an imported JSON field in Receipt is NOT authorization.
  if not valid_id(r.id) or not valid_key(r.key) or not re.fullmatch('[a-f0-9]{64}',r.sha) or type(r.size) is not int or (r.until is not None and type(r.until) is not int) or any(type(x) is not bool for x in (r.play,r.stage,r.require_live,r.local_grant)):fail('BAD_RECEIPT')
  with self.lock:self.counter+=1;self.catalog[r.id]=dc_replace(r,rev=self.counter);self.revoked.discard(r.id)
 def revoke(self,pid):
  with self.lock:self.revoked.add(pid)
 def close(self):
  with self.lock:
   if self.active:self.active.close()
   if self.fd>=0:os.close(self.fd);self.fd=-1
 def _policy(self,pid,keys):
  if self.fd<0:fail('CLOSED')
  if not valid_id(pid) or len(keys)!=1:fail('AMBIGUOUS')
  if pid in self.revoked:fail('REVOKED')
  r=self.catalog.get(pid)
  if r is None:fail('NO_RECEIPT')
  if r.key not in keys:fail('ID_FILE_MISMATCH')
  if r.kind not in ('creator_master','official_saved_copy','licensed_copy'):fail('UNSUPPORTED_SOURCE')
  if not r.play:fail('NO_PLAY_SCOPE')
  if not r.stage:fail('NO_STAGE_SCOPE')
  t=self.clock()
  if type(t) is not int or t<=0:fail('TIME_UNKNOWN')
  self.high=max(self.high,t)
  if r.until is not None and self.high>=r.until:fail('EXPIRED')
  if not r.local_grant:fail('NO_LOCAL_PERMISSION')
  if r.require_live and r.remote!='live':fail('UPSTREAM_UNAVAILABLE' if r.remote in ('removed','private') else 'UPSTREAM_UNKNOWN')
  if not 0<r.size<=MAX_SIZE:fail('SIZE_LIMIT')
  return r
 def classify(self,manifest):
  with self.lock:
   res={}
   for pid,keys in manifest.items():
    try:self._policy(pid,keys);res[pid]='ELIGIBLE_LOCAL'
    except Block as ex:res[pid]=str(ex)
   return res
 def prepare(self,pid,keys,cancel=lambda:False,after_read=lambda:None):
  with self.lock:
   r=self._policy(pid,keys)
   if self.preparing or self.active:fail('BUSY')
   self.preparing=True
  try:
   if cancel():fail('CANCELLED')
   try:
    with self.lock:
     if self.fd<0:fail('CLOSED')
     fd=os.open(r.key,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=self.fd);self.opens+=1
    with os.fdopen(fd,'rb') as f:
     sf=os.fstat(f.fileno())
     if not stat.S_ISREG(sf.st_mode):fail('FILE_UNAVAILABLE')
     if sf.st_size!=r.size:fail('SIZE_MISMATCH')
     h=hashlib.sha256();buf=bytearray()
     while len(buf)<r.size:
      if cancel():fail('CANCELLED')
      with self.lock:
       if self._policy(pid,keys).rev!=r.rev:fail('STALE_LEASE')
      x=f.read(min(65536,r.size-len(buf)))
      if not x:fail('SIZE_MISMATCH')
      h.update(x);buf.extend(x)
     if f.read(1):fail('SIZE_MISMATCH')
     if h.hexdigest()!=r.sha:fail('DIGEST_MISMATCH')
   except OSError:fail('FILE_UNAVAILABLE')
   after_read() # local synchronization hook in tests; not a URL, remote callback, or manifest field
   with self.lock:
    if cancel():fail('CANCELLED')
    if self._policy(pid,keys).rev!=r.rev:fail('STALE_LEASE')
    result=Lease(self,r,bytes(buf));self.active=result;return result
  finally:
   with self.lock:self.preparing=False
