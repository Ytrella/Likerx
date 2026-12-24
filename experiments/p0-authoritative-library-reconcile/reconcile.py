"""Offline, scoped relation reconciler. No HTTP, cookies, HTML parsing, or account discovery."""
import hashlib,json,re,sqlite3,time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

PAGE=256; MAX_ROWS=120_000; MAX_PAGES=2048
ZERO="0"*64
DATE={"likes":"liked_at","favorites":"saved_at","collection":"added_at","history":"watched_at"}
def pack(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
def sha(v):return hashlib.sha256(pack(v).encode()).hexdigest()
def roll(prior,page_hash):return hashlib.sha256(bytes.fromhex(prior)+bytes.fromhex(page_hash)).hexdigest()
def check(ok,why):
    if not ok:raise ValueError(why)
def token(x,maxlen=100):
    return isinstance(x,str) and 1<=len(x)<=maxlen and bool(re.fullmatch(r'[A-Za-z0-9._:-]+',x))
def exact(x):return isinstance(x,str) and re.fullmatch(r'[0-9]{1,32}',x) is not None
def positive(x):return type(x) is int and 0<x<2**62
def digest(x):return isinstance(x,str) and re.fullmatch(r'[0-9a-f]{64}',x) is not None
def scope(source,account,kind,collection=None):
    check(all(token(x,64) for x in (source,account)) and kind in DATE,"invalid source/account/relation")
    check((kind=="collection" and token(collection,64)) or (kind!="collection" and collection is None),"invalid collection")
    return [source,account,kind,collection]
def plancheck(m):
    check(type(m) is dict and set(m)==set("scope rev seq base region filter mode rows chain lease".split()),"plan shape")
    check(type(m["scope"]) is list and len(m["scope"])==4,"scope shape");scope(*m["scope"])
    check(token(m["rev"]) and positive(m["seq"]) and (m["base"] is None or token(m["base"])),"revision/order")
    check(token(m["region"],40) and token(m["filter"],64) and m["mode"] in ("complete","partial","delta"),"coverage")
    check(type(m["rows"]) is int and 0<=m["rows"]<=MAX_ROWS and digest(m["chain"]) and positive(m["lease"]),"plan limits")
def rowcheck(row,kind):
    check(type(row) is dict and set(row)<=set(("id","op","date","event")) and {"id","op"}<=set(row),"row schema")
    k=row["id"];op=row["op"];check(exact(k) and op in ("present","removed"),"row id/op")
    event=row.get("event");date=row.get("date")
    if kind=="history":
        check(token(event,100) and op=="present","stable history event required; history is append-only")
    else:check(event is None,"unexpected event id")
    if date is not None:
        check(type(date) is dict and set(date)=={"field","raw"} and date["field"] in (("source_observed_at", DATE[kind]) if op=="present" else ("source_observed_at","removed_at")),"source date field")
        raw=date["raw"]
        check(isinstance(raw,str) and len(raw)<=40 and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}(?:[T ][0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})?)?',raw),"source date format")
        datetime.fromisoformat(raw.replace("Z","+00:00"))
    return (event or k,k,op,pack(date) if date is not None else None)
class Book:
    def __init__(self,path,clock=time.time):
        self.clock=clock;self.db=sqlite3.connect(path,isolation_level=None,timeout=10)
        self.db.row_factory=sqlite3.Row
        self.db.executescript("""
        PRAGMA foreign_keys=ON; PRAGMA synchronous=FULL; PRAGMA secure_delete=ON; PRAGMA temp_store=FILE; PRAGMA cache_size=-4096;
        CREATE TABLE IF NOT EXISTS grant_(s TEXT PRIMARY KEY,permission TEXT NOT NULL,deadline INT NOT NULL,revoked INT NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS proof(s TEXT REFERENCES grant_ ON DELETE CASCADE,hash TEXT,PRIMARY KEY(s,hash));
        CREATE TABLE IF NOT EXISTS heads(s TEXT PRIMARY KEY REFERENCES grant_ ON DELETE CASCADE,issued INT NOT NULL DEFAULT 0,rev TEXT,mode TEXT,seq INT NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS runs(r INTEGER PRIMARY KEY,s TEXT REFERENCES grant_ ON DELETE CASCADE,rev TEXT,seq INT,plan TEXT,mode TEXT,state TEXT,
           next TEXT,terminal INT DEFAULT 0,n INT DEFAULT 0,pages INT DEFAULT 0,chain TEXT NOT NULL,UNIQUE(s,rev));
        CREATE UNIQUE INDEX IF NOT EXISTS one_open ON runs(s) WHERE state='open';
        CREATE TABLE IF NOT EXISTS received(r INT REFERENCES runs ON DELETE CASCADE,cursor TEXT,hash TEXT,PRIMARY KEY(r,cursor));
        CREATE TABLE IF NOT EXISTS stage(r INT REFERENCES runs ON DELETE CASCADE,k TEXT,id TEXT,op TEXT,date TEXT,PRIMARY KEY(r,k)) WITHOUT ROWID;
        CREATE TABLE IF NOT EXISTS members(s TEXT REFERENCES grant_ ON DELETE CASCADE,id TEXT,state TEXT,date TEXT,seq INT,PRIMARY KEY(s,id)) WITHOUT ROWID;
        CREATE TABLE IF NOT EXISTS events(s TEXT REFERENCES grant_ ON DELETE CASCADE,ek TEXT,id TEXT,date TEXT,seq INT,PRIMARY KEY(s,ek)) WITHOUT ROWID;
        CREATE INDEX IF NOT EXISTS hist_ids ON events(s,id);
        CREATE TABLE IF NOT EXISTS audit(s TEXT REFERENCES grant_ ON DELETE CASCADE,seq INT,id TEXT,op TEXT,reason TEXT,date TEXT,observed INT,PRIMARY KEY(s,seq,id)) WITHOUT ROWID;
        """)
    def close(self):self.db.close()
    @contextmanager
    def tx(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:yield
        except BaseException:self.db.rollback();raise
        else:self.db.commit()
    def install(self,sc,permission,deadline,pins=()):
        """Trusted administration only. Pins are exact plan SHA-256 receipts, NOT data-supplied flags."""
        key=pack(scope(*sc));check(token(permission) and positive(deadline),"invalid permission")
        with self.tx():
            prev=self.db.execute("SELECT permission,deadline,revoked FROM grant_ WHERE s=?",(key,)).fetchone()
            check(not prev or tuple(prev)==(permission,deadline,0),"cannot silently replace/revive grant")
            self.db.execute("INSERT OR IGNORE INTO grant_(s,permission,deadline) VALUES(?,?,?)",(key,permission,deadline))
            self.db.execute("INSERT OR IGNORE INTO heads(s) VALUES(?)",(key,))
            for h in pins:
                check(digest(h),"invalid attestation pin");self.db.execute("INSERT OR IGNORE INTO proof VALUES(?,?)",(key,h))
    def _gate(self,s,lease=None):
        g=self.db.execute("SELECT * FROM grant_ WHERE s=?",(s,)).fetchone()
        check(g and not g["revoked"] and self.clock()<g["deadline"],"no current grant")
        check(lease is None or self.clock()<lease,"snapshot lease expired")
    def revoke(self,sc):
        s=pack(scope(*sc))
        with self.tx():
            self.db.execute("UPDATE grant_ SET revoked=1 WHERE s=?",(s,))
            self.db.execute("DELETE FROM stage WHERE r IN (SELECT r FROM runs WHERE s=?)",(s,))
            self.db.execute("UPDATE runs SET state='revoked' WHERE s=? AND state='open'",(s,))
    def purge(self,sc):
        """Administrative local erasure, not a remote unlike or mutation of source history."""
        with self.tx():self.db.execute("DELETE FROM grant_ WHERE s=?",(pack(scope(*sc)),))
    def begin(self,m):
        plancheck(m);s=pack(m["scope"])
        with self.tx():
            self._gate(s,m["lease"]);h=self.db.execute("SELECT * FROM heads WHERE s=?",(s,)).fetchone()
            old=self.db.execute("SELECT * FROM runs WHERE s=? AND rev=?",(s,m["rev"])).fetchone()
            if old:
                check(old["plan"]==pack(m) and old["state"]=="open","conflicting or closed revision");return old["r"]
            check(m["seq"]>h["issued"],"stale/superseded order")
            check(not self.db.execute("SELECT 1 FROM runs WHERE s=? AND state='open'",(s,)).fetchone(),"another run is open")
            pinned=bool(self.db.execute("SELECT 1 FROM proof WHERE s=? AND hash=?",(s,sha(m))).fetchone())
            fullscope=m["region"]=="global" and m["filter"]=="unfiltered"
            mode=m["mode"] if pinned and fullscope else "partial"
            if mode=="delta":check(h["rev"] is not None and m["base"]==h["rev"],"delta checkpoint gap")
            if m["mode"]=="delta" and mode!="delta":mode="partial" # present observations only; tombstones fail below
            self.db.execute("UPDATE heads SET issued=? WHERE s=?",(m["seq"],s))
            return self.db.execute("INSERT INTO runs(s,rev,seq,plan,mode,state,next,chain) VALUES(?,?,?,?,?,'open','',?)",
                (s,m["rev"],m["seq"],pack(m),mode,ZERO)).lastrowid
    def abort(self,r,reason="aborted"):
        check(reason in {"aborted","410","401","403","429","CAPTCHA","DRM","SOURCE_ERROR","source_expired"},"unknown stop reason")
        with self.tx():
            self.db.execute("UPDATE runs SET state=? WHERE r=? AND state='open'",(reason,r))
            self.db.execute("DELETE FROM stage WHERE r=?",(r,))
    def reap_expired(self):
        """Drop stale staging after exclusive restart; a new source revision/sequence must begin from page zero."""
        closed=0
        with self.tx():
            for a in self.db.execute("SELECT runs.*,grant_.revoked AS rv,grant_.deadline AS until FROM runs JOIN grant_ USING(s) WHERE state='open'"):
                if a["rv"] or self.clock()>=min(json.loads(a["plan"])["lease"],a["until"]):
                    self.db.execute("DELETE FROM stage WHERE r=?",(a["r"],))
                    self.db.execute("UPDATE runs SET state='expired' WHERE r=?",(a["r"],));closed+=1
        return closed
    def checkpoint(self,r):
        a=self._run(r);self._gate(a["s"],json.loads(a["plan"])["lease"])
        return {k:a[k] for k in ("rev","next","terminal","pages","n","mode","state")}
    def _run(self,r):
        a=self.db.execute("SELECT * FROM runs WHERE r=?",(r,)).fetchone();check(a is not None,"unknown run");return a
    def page(self,r,p):
        with self.tx():
            a=self._run(r);m=json.loads(a["plan"]);self._gate(a["s"],m["lease"]);check(a["state"]=="open","run closed")
            check(type(p) is dict and set(p)==set("scope rev region filter cursor next rows".split()),"page shape")
            check(all(p[k]==m[k] for k in ("scope","rev","region","filter")),"scope/revision/coverage changed")
            cur,nxt,rows=p["cursor"],p["next"],p["rows"]
            check((cur=="" or token(cur,128)) and (nxt is None or token(nxt,128)) and type(rows) is list and len(rows)<=PAGE,"page bounds")
            # Validate bounded primitives before serializing a potentially untrusted page.
            records=[rowcheck(v,m["scope"][2]) for v in rows]
            ph=sha(p);past=self.db.execute("SELECT hash FROM received WHERE r=? AND cursor=?",(r,cur)).fetchone()
            if past:check(ph==past[0],"changed replay");return "duplicate_page"
            check(not a["terminal"] and cur==a["next"] and a["pages"]<MAX_PAGES and a["n"]+len(records)<=m["rows"],"missing/out-of-order/oversized page")
            check(nxt is None or (nxt!=cur and not self.db.execute("SELECT 1 FROM received WHERE r=? AND cursor=?",(r,nxt)).fetchone()),"cursor cycle")
            for k,id,op,date in records:
                check(op!="removed" or a["mode"]=="delta","tombstone not authorized for this scope")
                old=self.db.execute("SELECT id,op,date FROM stage WHERE r=? AND k=?",(r,k)).fetchone()
                if old:check(tuple(old)==(id,op,date),"conflicting duplicate identity")
                else:self.db.execute("INSERT INTO stage VALUES(?,?,?,?,?)",(r,k,id,op,date))
            self.db.execute("INSERT INTO received VALUES(?,?,?)",(r,cur,ph))
            self.db.execute("UPDATE runs SET next=?,terminal=?,n=n+?,pages=pages+1,chain=? WHERE r=?",(nxt,nxt is None,len(records),roll(a["chain"],ph),r))
            self._gate(a["s"],m["lease"]);return "staged"
    def finish(self,r):
        with self.tx():
            a=self._run(r);m=json.loads(a["plan"]);s=a["s"];seq=a["seq"];now=int(self.clock())
            self._gate(s,m["lease"]);check(a["state"]=="open" and a["terminal"] and a["n"]==m["rows"] and a["chain"]==m["chain"],"incomplete, changed or closed snapshot")
            result={"mode":a["mode"],"added":0,"removed":0,"absent_without_baseline":0,"history_new":0}
            if m["scope"][2]=="history":
                conflict=self.db.execute("""SELECT 1 FROM stage t JOIN events e ON e.s=? AND e.ek=t.k
                    WHERE t.r=? AND (e.id!=t.id OR e.date IS NOT t.date) LIMIT 1""",(s,r)).fetchone()
                check(not conflict,"immutable history conflict")
                result["history_new"]=self.db.execute("INSERT OR IGNORE INTO events SELECT ?,k,id,date,? FROM stage WHERE r=?",(s,seq,r)).rowcount
            else:
                self.db.execute("""INSERT INTO audit SELECT ?,?,t.id,t.op,CASE WHEN t.op='present' THEN 'positive_observation' WHEN m.id IS NULL THEN 'explicit_absence_without_baseline' ELSE 'explicit_tombstone' END,t.date,? FROM stage t
                   LEFT JOIN members m ON m.s=? AND m.id=t.id WHERE t.r=? AND (m.id IS NULL OR m.state!=t.op)""",(s,seq,now,s,r))
                self.db.execute("""INSERT INTO members SELECT ?,id,op,date,? FROM stage WHERE r=?
                    ON CONFLICT(s,id) DO UPDATE SET state=excluded.state,
                    date=CASE WHEN members.state=excluded.state THEN coalesce(excluded.date,members.date) ELSE excluded.date END,seq=excluded.seq""",(s,seq,r))
                if a["mode"]=="complete":
                    self.db.execute("""INSERT INTO audit SELECT ?,?,m.id,'removed','authoritative_absence',NULL,? FROM members m
                    WHERE m.s=? AND m.state='present' AND NOT EXISTS(SELECT 1 FROM stage t WHERE t.r=? AND t.k=m.id)""",(s,seq,now,s,r))
                    self.db.execute("""UPDATE members SET state='removed',date=NULL,seq=? WHERE s=? AND state='present'
                    AND NOT EXISTS (SELECT 1 FROM stage t WHERE t.r=? AND t.k=members.id)""",(seq,s,r))
                for op,why,n in self.db.execute("SELECT op,reason,count(*) FROM audit WHERE s=? AND seq=? GROUP BY op,reason",(s,seq)):
                    result["added" if op=="present" else "absent_without_baseline" if why=="explicit_absence_without_baseline" else "removed"]+=n
            self.db.execute("UPDATE heads SET rev=?,mode=?,seq=? WHERE s=?",(m["rev"],a["mode"],seq,s))
            self.db.execute("UPDATE runs SET state='committed' WHERE r=?",(r,))
            self.db.execute("DELETE FROM stage WHERE r=?",(r,))
            self.db.execute("DELETE FROM received WHERE r=?",(r,))
            self._gate(s,m["lease"]);return result
    def view(self,sc,id):
        # A short transaction keeps membership, head revision and grant from one consistent read.
        with self.tx():return self._view(sc,id)
    def _view(self,sc,id):
        check(exact(id),"invalid exact ID");s=pack(scope(*sc));self._gate(s)
        check(sc[2]!="history","history is an event stream")
        h=self.db.execute("SELECT * FROM heads WHERE s=?",(s,)).fetchone()
        x=self.db.execute("SELECT * FROM members WHERE s=? AND id=?",(s,id)).fetchone()
        # Delta only attests keys it touched; a partial predecessor must not become globally complete.
        current=x["state"] if x and x["seq"]==h["seq"] else (("removed" if x else "absent") if h["mode"]=="complete" else "unknown")
        if h["issued"]>h["seq"]:current="unknown" # newer attempted observation did not commit
        return {"id":id,"newer_uncommitted_attempt":h["issued"]>h["seq"],"last_known":x["state"] if x else "unknown","current":current,"source_date":json.loads(x["date"]) if x and x["date"] else None,"last_evidence_seq":x["seq"] if x else None,"as_of_revision":h["rev"]}
    def _stream(self,s,query):
        prev="";start=None
        while True:
            with self.tx():
                self._gate(s)
                epoch=tuple(self.db.execute("SELECT seq,issued FROM heads WHERE s=?",(s,)).fetchone())
                if start is None:start=epoch
                check(epoch==start,"source changed during export")
                batch=self.db.execute(query,(s,prev,PAGE)).fetchall()
            for x in batch:
                # No open read cursor or long SQLite transaction while caller consumes a row.
                self._gate(s);yield x
            if len(batch)<PAGE:break
            prev=batch[-1][0]
    def history(self,sc):
        s=pack(scope(*sc));check(sc[2]=="history","expected history")
        for event,id,date in self._stream(s,"SELECT ek,id,date FROM events WHERE s=? AND ek>? ORDER BY ek LIMIT ?"):
            yield {"event":event,"id":id,"source_date":json.loads(date) if date else None}
    def resolver_ids(self,sc):
        """Exact-ID pairs accepted by Resolver.enqueue; last-known present (scope), never metadata or inferred links."""
        s=pack(scope(*sc))
        query="SELECT DISTINCT id FROM events WHERE s=? AND id>? ORDER BY id LIMIT ?" if sc[2]=="history" else "SELECT id FROM members WHERE s=? AND id>? AND state='present' ORDER BY id LIMIT ?"
        for (k,) in self._stream(s,query):yield k,None
