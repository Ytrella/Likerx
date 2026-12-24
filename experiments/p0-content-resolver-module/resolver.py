"""Private, local, exact-string-ID resolver. No HTTP stack, media loading or credential handling."""
from __future__ import annotations
from contextlib import contextmanager
import hashlib,json,re,sqlite3,time
from pathlib import Path
from dataclasses import dataclass,asdict
from typing import Protocol
from urllib.parse import urlsplit
FIELDS=('canonical_url','caption','author','title','published_at','thumbnail_ref','media_ref','editorial_context')
FACTS=set(FIELDS)-{'canonical_url','editorial_context'}
STOP={'403','429','CAPTCHA','DRM','401','SOURCE_ERROR','INTERRUPTED','INVALID_PROVENANCE'}
def pack(v):return json.dumps(v,separators=(',',':'),ensure_ascii=False,sort_keys=True)
def exact(k):
    if not isinstance(k,str) or not re.fullmatch('[0-9]{1,32}',k):raise ValueError('exact ASCII decimal string required')
    return k
def canonical(k,url):
    if not isinstance(url,str) or len(url)>600 or not url.isascii() or any(ord(c)<=32 or ord(c)==127 for c in url):return False
    try:u=urlsplit(url)
    except ValueError:return False
    return u.scheme=='https' and u.netloc in ('www.tiktok.com','tiktok.com','m.tiktok.com') and not(u.query or u.fragment) and bool(re.fullmatch(r'/(?:@[A-Za-z0-9_.-]+/video|share/video|video)/'+exact(k)+'/?',u.path))
def validate_fields(k,fields,allowed):
    if not isinstance(fields,dict) or not set(fields)<=set(allowed):raise ValueError('field outside approved schema')
    out={}
    for f,v in fields.items():
        if v is None:continue
        if not isinstance(v,str) or len(v)>8192:raise ValueError('invalid field')
        if not v.strip():continue
        if f=='canonical_url' and not canonical(k,v):raise ValueError('URL does not attest exact ID')
        if f in ('thumbnail_ref','media_ref') and not re.fullmatch(r'local:[A-Za-z0-9_-]{1,128}',v):
            raise ValueError('only opaque local asset references supported')
        out[f]=v
    return out
@dataclass(frozen=True)
class Policy:
    source:str
    permission:str     # external authorization reference, NOT a bearer credential
    license:str        # rights boundary, e.g. owner-authorized-private-use-only
    scope:str          # exactly "private_local_metadata"
    allowed:tuple[str,...]
    ttl:int            # positive local lookup cache seconds
    miss_ttl:int       # negative / conflict cache seconds
    interval:int       # minimum whole seconds between source lookups
    not_after:int      # exclusive license/permission deadline (Unix UTC)
    priority:int       # lowest wins between independent fresh candidates
    def check(self):
        if not re.fullmatch(r'[a-z][a-z0-9_-]{0,63}',self.source) or self.scope!='private_local_metadata':raise ValueError('unauthorized policy')
        if any(not isinstance(s,str) or not s.strip() or len(s)>250 for s in (self.permission,self.license)):raise ValueError('rights evidence required')
        if not self.allowed or len(self.allowed)!=len(set(self.allowed)) or not set(self.allowed)<=set(FIELDS):raise ValueError('field scope')
        if any(type(v)!=int for v in (self.ttl,self.miss_ttl,self.interval,self.not_after,self.priority)) or min(self.ttl,self.miss_ttl,self.not_after)<1 or min(self.interval,self.priority)<0:raise ValueError('invalid limits')
@dataclass(frozen=True)
class Observation:
    item:str
    status:str    # match / missing / conflict
    fields:dict
    locator:str   # record pointer inside the bound snapshot, not a remote URL
class StopSource(Exception):
    def __init__(self,reason):
        self.reason=reason if reason in STOP else 'SOURCE_ERROR'
class Adapter(Protocol):
    revision:str  # SHA-256 of explicitly supplied source snapshot
    def lookup(self,item:str)->Observation:...
class JsonlSource:
    """No traversal out of the supplied JSONL path; never follows any links/asset references."""
    def __init__(self,path,policy,now=None):
        policy.check()
        if (int(time.time()) if now is None else now)>=policy.not_after:raise ValueError('expired source authorization')
        self.rows={};self.duplicates=0;self.conflicts=0;digest=hashlib.sha256()
        with Path(path).open('rb') as f:
            for i,line in enumerate(f,1):
                if len(line)>256_000:raise ValueError('oversize source row')
                digest.update(line)
                if not line.strip():continue
                try:
                    def unique(pairs):
                        keys=[k for k,v in pairs]
                        if len(keys)!=len(set(keys)):raise ValueError('duplicate object property')
                        return dict(pairs)
                    raw=json.loads(line,object_pairs_hook=unique);k=exact(raw.pop('id'))
                    vals=validate_fields(k,raw,policy.allowed)
                except (KeyError,AttributeError,ValueError,TypeError):raise ValueError('invalid local source record') from None
                obs=Observation(k,'match',vals,f'row:{i}')
                if k in self.rows:
                    old=self.rows[k]
                    if old.status=='conflict':continue
                    if old.fields==vals:self.duplicates+=1;continue
                    self.conflicts+=1;obs=Observation(k,'conflict',{},'duplicate-conflict')
                self.rows[k]=obs
        self.revision=digest.hexdigest()
    def lookup(self,item):
        exact(item)
        return self.rows.get(item,Observation(item,'missing',{},'no-match'))
class Resolver:
    def __init__(self,path):
        self.db=sqlite3.connect(path,isolation_level=None,timeout=5)
        self.db.row_factory=sqlite3.Row
        self.db.executescript("""
          PRAGMA foreign_keys=ON; PRAGMA synchronous=FULL; PRAGMA secure_delete=ON;
          CREATE TABLE IF NOT EXISTS sources(s TEXT PRIMARY KEY, policy TEXT NOT NULL, revision TEXT NOT NULL,
            halted TEXT, next_at INTEGER NOT NULL DEFAULT 0);
          CREATE TABLE IF NOT EXISTS inputs(id TEXT PRIMARY KEY,link TEXT);
          CREATE TABLE IF NOT EXISTS jobs(s TEXT REFERENCES sources ON DELETE CASCADE,id TEXT REFERENCES inputs,
            state TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(s,id));
          CREATE INDEX IF NOT EXISTS q ON jobs(s,state,id);
          CREATE TABLE IF NOT EXISTS cache(s TEXT REFERENCES sources ON DELETE CASCADE,id TEXT, status TEXT, fields TEXT,
            locator TEXT, checked INTEGER, expires INTEGER,PRIMARY KEY(s,id));
        """)
        self.bound={}
    def close(self):self.db.close()
    @contextmanager
    def tx(self):
        self.db.execute('BEGIN IMMEDIATE')
        try:yield
        except BaseException:self.db.rollback();raise
        else:self.db.commit()
    def bind(self,p:Policy,a:Adapter):
        p.check()
        if not re.fullmatch('[a-f0-9]{64}',a.revision):raise ValueError('immutable revision required')
        with self.tx():
            old=self.db.execute('SELECT policy,revision FROM sources WHERE s=?',(p.source,)).fetchone()
            if old and tuple(old)!=(pack(asdict(p)),a.revision):raise ValueError('policy or snapshot changed; explicit administrative replacement required')
            self.db.execute('INSERT OR IGNORE INTO sources(s,policy,revision) VALUES(?,?,?)',(p.source,pack(asdict(p)),a.revision))
        self.bound[p.source]=p,a
    def replace_local_snapshot(self,p:Policy,a:JsonlSource):
        """Administrative replacement for the same still-authorized local source. Never clears a stop."""
        p.check()
        if not isinstance(a,JsonlSource):raise ValueError('local snapshot required')
        with self.tx():
            old=self.db.execute('SELECT * FROM sources WHERE s=?',(p.source,)).fetchone()
            if not old or old['halted'] or old['policy']!=pack(asdict(p)):raise ValueError('no active unchanged authorization')
            if self.db.execute("SELECT 1 FROM jobs WHERE s=? AND state='claimed'",(p.source,)).fetchone():raise ValueError('source in flight')
            if old['revision']!=a.revision:
                self.db.execute('UPDATE sources SET revision=? WHERE s=?',(a.revision,p.source))
                self.db.execute('DELETE FROM cache WHERE s=?',(p.source,))
                self.db.execute("UPDATE jobs SET state='pending' WHERE s=?",(p.source,))
        self.bound[p.source]=p,a
    def enqueue(self,id_links,now):
        """Insert unique inputs; schedule new or expired receipts, never a claimed/halted replay."""
        with self.tx():
            for k,link in id_links:
                exact(k)
                if link is not None and not canonical(k,link):raise ValueError('invalid input URL')
                self.db.execute('INSERT INTO inputs VALUES(?,?) ON CONFLICT(id) DO UPDATE SET link=coalesce(inputs.link,excluded.link)',(k,link))
                for s,(p,_) in self.bound.items():
                    if now>=p.not_after:continue
                    self.db.execute("""INSERT INTO jobs(s,id,state) SELECT ?,?,'pending' FROM sources WHERE s=? AND halted IS NULL
                        ON CONFLICT(s,id) DO UPDATE SET state='pending' WHERE jobs.state='done' AND
                        NOT EXISTS(SELECT 1 FROM cache WHERE s=jobs.s AND id=jobs.id AND expires>?)""",(s,k,s,now))
    def _halt(self,s,reason):
        with self.tx():
            self.db.execute('UPDATE sources SET halted=? WHERE s=? AND halted IS NULL',(reason,s))
            self.db.execute("UPDATE jobs SET state='uncertain' WHERE s=? AND state='claimed'",(s,))
    def recover_interrupted(self):
        """Only after exclusive worker restart. At-most-once claim, no replay of ambiguous calls."""
        for row in self.db.execute("SELECT DISTINCT s FROM jobs WHERE state='claimed'").fetchall():self._halt(row[0],'INTERRUPTED')
    def expire_permissions(self,now):
        for s,(p,_) in list(self.bound.items()):
            if now>=p.not_after:self.revoke(s,'EXPIRED')
    def prune_expired(self,now):
        """Explicit maintenance: delete expired payloads even for unbound sources in this DB."""
        policies=self.db.execute('SELECT s,policy,halted FROM sources').fetchall()
        for s,raw,gate in policies:
            if now>=json.loads(raw)['not_after'] and gate!='REVOKED':self.revoke(s,'EXPIRED')
        with self.tx():
            return self.db.execute('DELETE FROM cache WHERE expires<=?',(now,)).rowcount
    def revoke(self,s,reason='REVOKED'):
        if reason not in ('REVOKED','EXPIRED'):raise ValueError('invalid revocation')
        with self.tx():
            self.db.execute('DELETE FROM cache WHERE s=?',(s,))
            self.db.execute("UPDATE sources SET halted=? WHERE s=?",(reason,s))
            self.db.execute("UPDATE jobs SET state='closed' WHERE s=?",(s,))
    def step(self,s,now,finish_clock=None):
        p,a=self.bound[s]
        if now>=p.not_after:self.revoke(s,'EXPIRED');return 'EXPIRED'
        with self.tx():
            src=self.db.execute('SELECT * FROM sources WHERE s=?',(s,)).fetchone()
            if src['halted']:return src['halted']
            if src['revision']!=a.revision:return 'ADAPTER_STALE'
            if src['next_at']>now:return 'RATE_WAIT'
            if self.db.execute("SELECT 1 FROM jobs WHERE s=? AND state='claimed'",(s,)).fetchone():return 'IN_FLIGHT'
            row=self.db.execute("SELECT id FROM jobs WHERE s=? AND state='pending' ORDER BY id LIMIT 1",(s,)).fetchone()
            if not row:return 'IDLE'
            k=row[0]
            self.db.execute("UPDATE jobs SET state='claimed',attempts=attempts+1 WHERE s=? AND id=?",(s,k))
            self.db.execute('UPDATE sources SET next_at=? WHERE s=?',(now+p.interval,s))
        try:
            o=a.lookup(k)
            if o.item!=k or o.status not in ('match','missing','conflict') or not isinstance(o.locator,str) or not re.fullmatch(r'[A-Za-z0-9:_.-]{1,128}',o.locator):raise StopSource('INVALID_PROVENANCE')
            try:values=validate_fields(k,o.fields,p.allowed)
            except ValueError:raise StopSource('INVALID_PROVENANCE') from None
            if o.status!='match' and values:raise StopSource('INVALID_PROVENANCE')
        except StopSource as e:self._halt(s,e.reason);return e.reason
        except Exception:self._halt(s,'SOURCE_ERROR');return 'SOURCE_ERROR'
        finished=max(now,int(finish_clock())) if finish_clock else now
        if finished>=p.not_after:self.revoke(s,'EXPIRED');return 'EXPIRED'
        with self.tx():
            # Re-check the persisted gate: a concurrent revocation must win.
            gate=self.db.execute('SELECT halted FROM sources WHERE s=?',(s,)).fetchone()[0]
            if gate:return gate
            expiry=min(p.not_after,finished+(p.ttl if o.status=='match' else p.miss_ttl))
            self.db.execute('INSERT OR REPLACE INTO cache VALUES(?,?,?,?,?,?,?)',(s,k,o.status,pack(values),o.locator,finished,expiry))
            self.db.execute("UPDATE jobs SET state='done' WHERE s=? AND id=?",(s,k))
        return o.status
    def view(self,k,now):
        exact(k);self.expire_permissions(now)
        fields=dict.fromkeys(FIELDS);evidence={};stale=0;receipts=[]
        for s,(p,a) in sorted(self.bound.items(),key=lambda kv:(kv[1][0].priority,kv[0])):
            r=self.db.execute('SELECT c.*,src.halted,src.revision FROM cache c JOIN sources src ON src.s=c.s WHERE c.s=? AND c.id=?',(s,k)).fetchone()
            if not r or r['halted'] in ('EXPIRED','REVOKED') or r['revision']!=a.revision:continue
            if now<r['checked'] or now>=r['expires']:stale+=1;continue
            ev=dict(source=s,revision=a.revision,locator=r['locator'],permission=p.permission,license=p.license,scope=p.scope,checked=r['checked'],expires=r['expires'])
            receipts.append(dict(ev,status=r['status']))
            if r['status']=='match':
                for f,v in json.loads(r['fields']).items():
                    if fields[f] is None:fields[f]=v;evidence[f]=ev
        inp=self.db.execute('SELECT link FROM inputs WHERE id=?',(k,)).fetchone()
        if fields['canonical_url'] is None and inp and inp[0]:
            fields['canonical_url']=inp[0];evidence['canonical_url']={'source':'owner_input','scope':'reference_only'}
        filled=sum(fields[f] is not None for f in FACTS)
        state=('metadata_complete' if filled==len(FACTS) else 'metadata_partial') if filled else ('editorial_only_original_unknown' if fields['editorial_context'] else ('link_only_unknown' if fields['canonical_url'] else 'unknown'))
        return dict(id=k,state=state,fields=fields,evidence=evidence,receipts=receipts,expired_receipts=stale)
    def checkpoint(self):
        return {s:{'gate':v,'next_at':t,'jobs':dict(self.db.execute('SELECT state,count(*) FROM jobs WHERE s=? GROUP BY state',(s,))),
                'attempts':self.db.execute('SELECT coalesce(sum(attempts),0) FROM jobs WHERE s=?',(s,)).fetchone()[0]}
                for s,v,t in self.db.execute('SELECT s,halted,next_at FROM sources ORDER BY s')}
