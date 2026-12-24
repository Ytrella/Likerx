"""Host laboratory. LocalTree is a temp-filesystem stand-in, NOT an Android SAF implementation.
No network, account integration, schema parsing, bulk import, or file modification by Inbox.
Only test_inbox.py constructs LocalTree with its own TemporaryDirectory.
"""
import hashlib, io, os, sqlite3, stat, zipfile, zlib
from pathlib import Path

MAX_ZIP=2*1024*1024; MAX_JSON=4*1024*1024; MAX_CANDIDATES=32; MAX_LIST=256; SETTLE=30
class Crash(RuntimeError): pass
def fault(hook, point):
    if callable(hook): hook(point)
    elif hook==point:raise Crash()
class Revoked(Exception):pass
class Overfull(Exception):pass
class Unready(Exception):pass

class LocalTree:
    def __init__(self,tree):
        self.root=Path(tree);self.revoked=False;self.partial=set();self.opens=0;self.unknown_size=False;self.changed_after_read=False
    def grant(self):
        if self.revoked:raise Revoked()
    def children(self):
        self.grant();out=[]
        with os.scandir(self.root) as it:
            for count,e in enumerate(it,1):
                if count>MAX_LIST:raise Overfull()
                if e.name.lower().endswith('.zip') and e.is_file(follow_symlinks=False):out.append(e.name)
                if len(out)>MAX_CANDIDATES:raise Overfull()
        return out
    def snapshot(self,doc):
        self.grant()
        if not doc or '/' in doc or doc in self.partial:raise Unready()
        p=self.root/doc;st=p.stat(follow_symlinks=False)
        if not stat.S_ISREG(st.st_mode):raise Unready()
        declared=None if self.unknown_size else st.st_size
        if declared is not None and not 0<declared<=MAX_ZIP:raise Unready()
        # No following symbolic links; no paths from an archive used to create filesystem paths.
        with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW),'rb') as fh:
            self.opens+=1; raw=fh.read(MAX_ZIP+1);end=os.fstat(fh.fileno())
        self.grant()
        if self.changed_after_read or not 0<len(raw)<=MAX_ZIP or declared not in (None,len(raw)) or (st.st_ino,st.st_size,st.st_mtime_ns)!=(end.st_ino,end.st_size,end.st_mtime_ns):raise Unready()
        return raw

def candidate_key(raw):
    """Container integrity only. One root JSON member, bounds enforced, no extraction or JSON fields."""
    if len(raw)>MAX_ZIP:raise Unready()
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            infos=z.infolist()
            if len(infos)!=1:raise Unready()
            i=infos[0]
            if '/' in i.filename or '\\' in i.filename or not i.filename.lower().endswith('.json') or i.flag_bits&1 or i.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED) or not 0<i.file_size<=MAX_JSON:raise Unready()
            total=0
            with z.open(i) as src:
                while True:
                    b=src.read(min(65536,MAX_JSON-total+1))
                    if not b:break
                    total+=len(b)
                    if total>MAX_JSON:raise Unready()
            if total!=i.file_size:raise Unready()
    except (zipfile.BadZipFile,RuntimeError,NotImplementedError,EOFError,zlib.error,ValueError) as e:raise Unready() from e
    return hashlib.sha256(raw).hexdigest()

class Inbox:
    def __init__(self,ledger):
        self.db=sqlite3.connect(ledger)
        self.db.executescript('''CREATE TABLE IF NOT EXISTS gate(id INTEGER PRIMARY KEY CHECK(id=1), enabled INTEGER NOT NULL);
            INSERT OR IGNORE INTO gate VALUES(1,1);
            CREATE TABLE IF NOT EXISTS observe(doc TEXT PRIMARY KEY,digest TEXT NOT NULL,since INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS outbox(digest TEXT PRIMARY KEY,doc TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS receipt(digest TEXT PRIMARY KEY);''')
    def close(self):self.db.close()
    def enabled(self):return bool(self.db.execute('SELECT enabled FROM gate').fetchone()[0])
    def disable(self):
        with self.db:
            self.db.execute('UPDATE gate SET enabled=0');self.db.execute('DELETE FROM observe');self.db.execute('DELETE FROM outbox')
    def regrant(self):
        # Separate simulated EXPLICIT user action; does not create a SAF OS permission.
        with self.db:self.db.execute('UPDATE gate SET enabled=1')
    def counts(self):return tuple(self.db.execute('SELECT (SELECT count(*) FROM outbox),(SELECT count(*) FROM receipt)').fetchone())
    def drop_doc(self,doc):
        self.db.execute('DELETE FROM observe WHERE doc=?',(doc,));self.db.execute('DELETE FROM outbox WHERE doc=?',(doc,))
    def scan(self,tree,now,crash=None):
        if not self.enabled():return 'PAUSED'
        try:
            docs=set(tree.children())
            with self.db:
                for doc, in self.db.execute('SELECT doc FROM observe').fetchall():
                    if doc not in docs:self.drop_doc(doc)
            for doc in sorted(docs):
                try:key=candidate_key(tree.snapshot(doc))
                except (Unready,FileNotFoundError):
                    with self.db:self.drop_doc(doc)
                    continue
                with self.db:
                    row=self.db.execute('SELECT digest,since FROM observe WHERE doc=?',(doc,)).fetchone()
                    if not row or row[0]!=key or now<row[1]:
                        self.drop_doc(doc);self.db.execute('INSERT INTO observe VALUES(?,?,?)',(doc,key,now));continue
                    if now-row[1]<SETTLE:continue
                    fault(crash,'before_enqueue')
                    if not self.db.execute('SELECT 1 FROM receipt WHERE digest=?',(key,)).fetchone():
                        self.db.execute('INSERT OR REPLACE INTO outbox VALUES(?,?)',(key,doc))
                        fault(crash,'after_insert_before_commit')
                fault(crash,'after_enqueue')
            return 'SCANNED'
        except Revoked:self.disable();return 'NEEDS_GRANT'
        except Overfull:return 'TOO_MANY'
        except OSError:return 'UNAVAILABLE'
    def dispatch(self,tree,crash=None):
        if not self.enabled():return 'PAUSED'
        try:
            tree.grant()
            for key,doc in self.db.execute('SELECT digest,doc FROM outbox ORDER BY digest').fetchall():
                try:
                    snapshot=tree.snapshot(doc)
                    if candidate_key(snapshot)!=key:raise Unready()
                except (Unready,FileNotFoundError):
                    with self.db:self.drop_doc(doc)
                    continue
                # Stub receiver: consumes fixed idempotency key on an immutable bytes snapshot.
                # A real consumer would need its own atomic/equivalent contract. No semantic import here.
                with self.db:self.db.execute('INSERT OR IGNORE INTO receipt VALUES(?)',(key,))
                fault(crash,'after_accept')
                with self.db:self.db.execute('DELETE FROM outbox WHERE digest=?',(key,))
            return 'DISPATCHED'
        except Revoked:self.disable();return 'NEEDS_GRANT'
        except OSError:return 'UNAVAILABLE'
