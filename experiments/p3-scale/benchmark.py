#!/usr/bin/env python3
"""Synthetic text and vectors ONLY. No downloads or network client. Run from any path."""
from pathlib import Path
import argparse,ctypes as ct,datetime,json,os,platform,resource,sqlite3,subprocess,sys,tempfile,time
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'): os.environ[key]='1'
import numpy as np
HERE=Path(__file__).resolve().parent
SEED=20261224; D=384; Q=64; K=10; FLAGS=['-std=c11','-O3','-ffast-math','-march=native','-fPIC','-shared']
now=time.perf_counter
def norm(z): return z/np.linalg.norm(z,axis=-1,keepdims=True)
def quant(v):
    a=np.rint(v*(127/np.max(np.abs(v),axis=-1,keepdims=True))).clip(-127,127).astype('i1')
    return a,(1/np.linalg.norm(a.astype('f4'),axis=-1)).astype('f4')
def top(s,k):
    # deterministic tie break: lowest zero-based row at boundary.
    ix=np.argpartition(s,-k)[-k:]; threshold=s[ix].min()
    gt=ix[s[ix]>threshold]; ties=np.flatnonzero(s==threshold)[:k-len(gt)]
    keep=np.concatenate((gt,ties)); return keep[np.lexsort((keep,-s[keep]))]
def stats(ms):
    return dict(p50_ms=float(np.percentile(ms,50)),p95_ms=float(np.percentile(ms,95)),qps=len(ms)*1000/sum(ms),queries=len(ms))
def textrows(n):
    topics=['кухня','спорт','город','поездка','ремонт','природа','книги','техника']
    for i in range(n):
        yield i+1,f'Тест {topics[i%8]} item{i:06d}',f'Синтетическая запись серия{i%127} group{i%97} sample local text',i%37
def makefts(p,n):
    con=sqlite3.connect(p); con.execute('pragma journal_mode=delete'); con.execute('pragma synchronous=full')
    con.execute('create table posts(id integer primary key,title text not null,body text not null, label integer not null)')
    t=now()
    with con: con.executemany('insert into posts values(?,?,?,?)',textrows(n))
    build=now()-t; base=p.stat().st_size; t=now()
    with con:
        con.execute("create virtual table fts using fts5(title,body,content='posts',content_rowid='id',tokenize='unicode61')")
        con.execute("insert into fts(fts) values('rebuild')")
    idx=now()-t
    assert con.execute('pragma integrity_check').fetchone()[0]=='ok'
    con.execute("insert into fts(fts,rank) values('integrity-check',1)"); con.commit()
    # Cardinality check and complete expected membership independently of FTS ranking.
    needles=[('город',set(range(3,n+1,8))),('group13',set(range(14,n+1,97))),('item000011',{12}),('неттакоготокена',set())]
    for key,expected in needles:
        assert {r[0] for r in con.execute('select rowid from fts where fts match ?',(key,))}==expected
    terms={'unique':[f'item{(i*1543+13)%n:06d}' for i in range(Q)],'broad':['кухня','спорт','город','поездка','ремонт','природа','книги','техника']*(Q//8)}
    out={}
    for typ,queries in terms.items():
        def run(k): return con.execute('select rowid from fts where fts match ? order by rank,rowid limit 10',(k,)).fetchall()
        for k in queries[:4]: run(k)
        ms=[]
        for k in queries:
            t=now(); ids=run(k); ms.append(1000*(now()-t)); assert len(ids)==(1 if typ=='unique' else 10)
        out[typ]=dict(stats(ms),samples_ms=ms)
    assert con.execute('select count(*) from posts').fetchone()[0]==n
    page=con.execute('pragma page_size').fetchone()[0]; con.close()
    return dict(plain_bytes=base,with_fts_bytes=p.stat().st_size,fts_growth_bytes=p.stat().st_size-base,page_bytes=page,insert_s=build,insert_rows_s=n/build,fts_rebuild_s=idx,fts_rows_s=n/idx,fts=out,exact_set_checks=4)
def makevec(path,n):
    rng=np.random.default_rng(SEED); t=now()
    with (path/'f32').open('wb') as f,(path/'i8').open('wb') as i,(path/'inv').open('wb') as inv:
        for b in range(0,n,1024):
            z=norm(rng.standard_normal((min(n-b,1024),D),dtype=np.float32))
            a,s=quant(z); z.tofile(f); a.tofile(i); s.tofile(inv)
    return dict(build_both_formats_s=now()-t,f32_bytes=(path/'f32').stat().st_size,i8_bytes=(path/'i8').stat().st_size+(path/'inv').stat().st_size)
def queries(): return norm(np.random.default_rng(SEED+1).standard_normal((Q+4,D),dtype='f4'))
def work(path,n,fmt,lib):
    tp=ct.c_void_p; so=ct.CDLL(str(lib))
    so.fscan.argtypes=[tp,tp,tp,ct.c_size_t,ct.c_size_t]; so.fscan.restype=None
    so.iscan.argtypes=[tp,tp,tp,ct.c_float,tp,ct.c_size_t,ct.c_size_t];so.iscan.restype=None
    v=np.memmap(path/fmt,dtype='f4' if fmt=='f32' else 'i1',mode='r',shape=(n,D))
    inv=None if fmt=='f32' else np.memmap(path/'inv',dtype='f4',mode='r',shape=n)
    q=queries(); s=np.empty(n,'f4'); ms=[]; ids=[]; ptr=lambda x:x.ctypes.data
    for j,x in enumerate(q):
        t=now()
        if fmt=='f32': so.fscan(ptr(v),ptr(x),ptr(s),n,D)
        else:
            a,si=quant(x); so.iscan(ptr(v),ptr(a),ptr(inv),si,ptr(s),n,D)
        winners=top(s,K); dt=(now()-t)*1000
        if j==0: first=dt
        if j>=4: ms.append(dt); ids.append(winners.tolist())
    # Numerical reference independent from the ranking kernel, exact float64 on a slice for last query.
    sl=min(n,512)
    ref=(v[:sl].astype('f8') @ x.astype('f8')) if fmt=='f32' else ((v[:sl].astype('f8') @ a.astype('f8'))*inv[:sl]*si)
    maxerr=float(np.max(np.abs(s[:sl]-ref))); assert maxerr<3e-6
    return dict(stats(ms),first_ms=first,samples_ms=ms,ids=ids,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,float64_check_maxerr=maxerr)
def collect(d,n,lib):
    d.mkdir(); r=dict(n=n,**makefts(d/'posts.sqlite',n),**makevec(d,n))
    r['runs']=[]
    for formats in [('f32','i8'),('i8','f32')]:
        trial={}
        for f in formats:
            rec=json.loads(subprocess.check_output([sys.executable,str(HERE/'benchmark.py'),'--worker',str(d),str(n),f,str(lib)]))
            trial[f]=rec
        af=trial['f32']['ids']; ai=trial['i8']['ids']
        counts=[len(set(x)&set(y)) for x,y in zip(af,ai)]
        trial['overlap_count']=sum(counts);trial['recall_at10']=sum(counts)/(Q*K);trial['top1_match']=sum(x[0]==y[0] for x,y in zip(af,ai))/Q
        if r['runs']: assert af==r['runs'][0]['f32']['ids'] and ai==r['runs'][0]['i8']['ids']
        r['runs'].append(trial)
    r['combined']={f:stats([dt for run in r['runs'] for dt in run[f]['samples_ms']]) for f in ('f32','i8')}
    return r
def env():
    info=Path('/proc/cpuinfo').read_text(); model=next((l.split(':',1)[1].strip() for l in info.splitlines() if l.startswith('model name')),None)
    mem=next((l.split(':',1)[1].strip() for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemTotal:')),None)
    return dict(arch=platform.machine(),os=platform.system()+' '+platform.release(),model=model,reported_memtotal=mem,allowed_cpus=sorted(os.sched_getaffinity(0)),python=platform.python_version(),numpy=np.__version__,sqlite=sqlite3.sqlite_version,compiler=subprocess.check_output(['cc','--version'],text=True).splitlines()[0],cc_flags=FLAGS)
def main():
    p=argparse.ArgumentParser(); p.add_argument('--worker',nargs=4);p.add_argument('--rows',nargs='+',type=int,default=[25000,100000]);p.add_argument('--out',type=Path);a=p.parse_args()
    if a.worker:
        path,n,f,lib=a.worker; print(json.dumps(work(Path(path),int(n),f,Path(lib))));return
    assert all(n>=128 for n in a.rows); t=now()
    with tempfile.TemporaryDirectory(prefix='likerx-p3-') as tmp:
        path=Path(tmp); lib=path/'scan.so'
        e=env()
        # Single logical CPU; child runs inherit affinity. Availability may differ on rerun.
        selected=min(os.sched_getaffinity(0)); os.sched_setaffinity(0,{selected})
        subprocess.run(['cc',*FLAGS,str(HERE/'scan.c'),'-o',str(lib)],check=True)
        out=dict(start_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),env=e,pinned_cpu=selected,seed=SEED,dim=D,timed_queries=Q,trials=2,scales=[collect(path/str(n),n,lib) for n in a.rows])
    out['elapsed_s']=now()-t
    if a.out: a.out.write_text(json.dumps(out,ensure_ascii=False,indent=1)+'\n')
    else: print(json.dumps(out))
if __name__=='__main__': main()
