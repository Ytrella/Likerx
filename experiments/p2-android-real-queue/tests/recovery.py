"""Host Linux JNI+ORT->actual SQLite statement contract with process loss. Android runtime is distinct."""
import sqlite3,os,subprocess,pathlib,sys,struct
W=pathlib.Path(os.environ['W']); name=W/'q.sqlite'; q=dict(l.split('=',1) for l in pathlib.Path(sys.argv[1]).read_text().splitlines() if l and not l.startswith('#')); E='host-pinned-real-ort-v1'
def db():
 d=sqlite3.connect(name,isolation_level=None);d.execute('PRAGMA journal_mode=WAL');d.execute('PRAGMA synchronous=FULL');return d
def child(when):
 d=db(); rows=list(d.execute(q['next'],(4,))); assert len(rows)==4
 out=W/'vectors';subprocess.run(['java','-cp',os.environ['CP'],'lab.connect.realqueue.Host',os.environ['ASSETS'],str(rows[0][0]),str(out)],check=True)
 blob=out.read_bytes();assert len(blob)==4*1536
 for i in range(4):
  v=struct.unpack('<384f',blob[i*1536:(i+1)*1536]);assert abs(sum(x*x for x in v)-1)<.002
 if when=='after_encode':os._exit(73)
 d.execute('begin immediate');added=0
 for i,row in enumerate(rows):
  assert d.execute(q['valid'],row).fetchone()
  d.execute(q['put'],(blob[i*1536:(i+1)*1536],*row));added+=d.execute('select changes()').fetchone()[0];d.execute(q['ack'],row)
  if when=='between_rows' and i==1:os._exit(73)
 d.execute(q['checkpoint'],(added,));d.execute('commit')
 if when=='after_commit':os._exit(73)
 d.close()
if len(sys.argv)>2:child(sys.argv[2]);sys.exit()
d=db()
for k in ['create_cfg','seed_cfg','create_items','create_vec','create_dirty_ix','on_rev','on_engine']:d.execute(q[k])
d.execute('update cfg set consent=1,engine=?',(E,));d.executemany('insert into item(slot,rev) values(?,1)',[(i,) for i in range(8)]);d.close()
def count():
 d=db();r=(*d.execute('select effects,checkpoints from cfg').fetchone(),d.execute('select count(*) from vec').fetchone()[0],d.execute('select count(*) from item where dirty').fetchone()[0]);d.close();return r
for stage,rc,expected in [('after_encode',73,(0,0,0,8)),('between_rows',73,(0,0,0,8)),('after_commit',73,(4,1,4,4)),('finish',0,(8,2,8,0))]:
 p=subprocess.run([sys.executable,__file__,sys.argv[1],stage]);assert p.returncode==rc,(p.returncode,rc);assert count()==expected,(count(),expected);print(stage,rc,expected,flush=True)
d=db();assert not list(d.execute(q['next'],(4,)));assert d.execute('select count(distinct hex(v)) from vec').fetchone()[0]==8;assert d.execute('pragma integrity_check').fetchone()==('ok',);print("PASS 3 abrupt processes + final recovery, 8 unique live vectors stored once, dirty=0, SQLite integrity OK.")
