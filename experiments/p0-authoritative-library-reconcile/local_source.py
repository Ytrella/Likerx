"""Explicit local file adapter; a plan/stream is NOT consent, and is never an attestation pin."""
import argparse,json,sqlite3,sys
from pathlib import Path
from reconcile import Book,check,plancheck,scope,pack,sha,positive,digest
MAX_LINE=262144
def unique(pairs):
    d={}
    for k,v in pairs:
        check(k not in d,"duplicate JSON key");d[k]=v
    return d
def lines(f):
    while True:
        raw=f.readline(MAX_LINE+1)
        if not raw:return
        check(len(raw)<=MAX_LINE and raw.strip(),"oversize/empty input line")
        yield json.loads(raw,object_pairs_hook=unique)
def apply(book,grant_path,inpath):
    # Grant file is supplied separately by the local owner/administrative integration, not by the source.
    with Path(grant_path).open('rb') as f:
        it=lines(f);g=next(it,None);check(g is not None and next(it,None) is None,"expected separate one-record grant")
    check(type(g) is dict and set(g)=={"scope","permission_ref","deadline","pins"} and type(g["pins"]) is list and len(g["pins"])<=4096,"grant schema")
    sc=scope(*g["scope"])
    with Path(inpath).open('rb') as f:
        it=lines(f);m=next(it,None);plancheck(m);check(m["scope"]==sc,"source is outside authorized scope")
        book.install(sc,g["permission_ref"],g["deadline"],g["pins"])
        s=pack(sc);book._gate(s)
        old=book.db.execute("SELECT * FROM runs WHERE s=? AND rev=?",(s,m["rev"])).fetchone()
        if old and old["state"]=="committed":
            check(old["plan"]==pack(m),"conflicting reused revision")
            return {"status":"already_committed","mode":old["mode"],"seq":old["seq"]} # no new data consulted/applied
        r=book.begin(m)
        try:
            for p in it:book.page(r,p)
            result=book.finish(r)
        except (ValueError,UnicodeError,RecursionError):
            book.abort(r);raise
    return {"status":"committed","seq":m["seq"],**result}
if __name__=="__main__":
    a=argparse.ArgumentParser(description="Local scoped reconciliation only; no network operations.")
    a.add_argument("--db",required=True,type=Path);a.add_argument("--grant",required=True,type=Path);a.add_argument("--source",required=True,type=Path)
    v=a.parse_args();b=Book(v.db)
    try:print(json.dumps(apply(b,v.grant,v.source),sort_keys=True))
    except (ValueError,OSError,sqlite3.Error) as e:raise SystemExit("Local source rejected; no partial relation commit: "+str(e)) from None
    finally:b.close()
