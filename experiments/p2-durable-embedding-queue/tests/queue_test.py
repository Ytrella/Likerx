"""Process-crash harness over the same SQL asset executed by the Android prototype; synthetic vectors only."""
import pathlib,sqlite3,struct,subprocess,sys,tempfile,unittest,os,math
ROOT=pathlib.Path(__file__).resolve().parents[1]
def sql():
 return dict(line.split('=',1) for line in (ROOT/'assets/queue.properties').read_text().splitlines() if line and not line.startswith('#'))
Q=sql(); EXPECTED={'create_cfg','seed_cfg','create_items','create_vec','next','valid','put','prune','checkpoint','fresh'}
def db(p):
 d=sqlite3.connect(p,timeout=3,isolation_level=None);d.execute('PRAGMA journal_mode=WAL');d.execute('PRAGMA synchronous=FULL');return d
def init(d,n=8):
 for k in ['create_cfg','seed_cfg','create_items','create_vec','create_dirty_ix','on_rev','on_engine']:d.execute(Q[k]);
 d.execute('UPDATE cfg SET consent=1');d.executemany('INSERT INTO item(slot,rev) VALUES(?,1)',[(i,) for i in range(n)])
def next_batch(d):return d.execute(Q['next'],(4,)).fetchall()
# PK order is slot,content_rev,engine; epoch is only a cancellation fence, not an identity.
def synthetic(row):return struct.pack('<384f',1.0,*([0.0]*383))
def commit(d,rows,die=None):
 d.execute('BEGIN IMMEDIATE');added=0
 try:
  if any(not d.execute(Q['valid'],r).fetchone() for r in rows):d.rollback();return -1
  for index,r in enumerate(rows):
   d.execute(Q['put'],(synthetic(r),)+tuple(r));n=d.execute('SELECT changes()').fetchone()[0];added+=n
   if n:d.execute(Q['prune'],(r[0],r[1],r[2]))
   d.execute(Q['ack'],tuple(r))
   if index==0 and die=='between_rows':os._exit(73)
  if added:d.execute(Q['checkpoint'],(added,))
  if die=='after_checkpoint_before_commit':os._exit(73)
  d.commit()
 except BaseException:d.rollback();raise
 if die=='after_commit_before_return':os._exit(73)
 return added
def drain(d):
 while (r:=next_batch(d)):commit(d,r)
def state(d):return(d.execute(Q['fresh']).fetchone()[0],)+tuple(d.execute('SELECT effects,checkpoints FROM cfg').fetchone())
class Cases(unittest.TestCase):
 def setUp(self):self.t=tempfile.TemporaryDirectory();self.p=pathlib.Path(self.t.name)/'q';self.d=db(self.p);init(self.d)
 def tearDown(self):self.d.close();self.t.cleanup()
 def test_complete_then_replay(self):r=next_batch(self.d);self.assertEqual(commit(self.d,r),4);self.assertEqual(commit(self.d,r),0);self.assertEqual(state(self.d),(4,4,1));drain(self.d);self.assertEqual(state(self.d),(8,8,2));self.assertEqual(next_batch(self.d),[])
 def test_pause_and_resume(self):r=next_batch(self.d);self.d.execute('UPDATE cfg SET paused=1,epoch=epoch+1');self.assertEqual(commit(self.d,r),-1);self.assertEqual(next_batch(self.d),[]);self.d.execute('UPDATE cfg SET paused=0,epoch=epoch+1');drain(self.d);self.assertEqual(state(self.d),(8,8,2))
 def test_opt_out_fence(self):r=next_batch(self.d);self.d.execute('UPDATE cfg SET consent=0,epoch=epoch+1');self.assertEqual(commit(self.d,r),-1);self.assertEqual(next_batch(self.d),[]);self.assertEqual(state(self.d),(0,0,0))
 def test_model_change(self):r=next_batch(self.d);self.d.execute("UPDATE cfg SET engine='fixture-v2',epoch=epoch+1");self.assertEqual(commit(self.d,r),-1);self.assertEqual(next_batch(self.d)[0][2],'fixture-v2');drain(self.d);self.assertEqual(state(self.d),(8,8,2))
 def test_content_change_during_inference(self):r=next_batch(self.d);self.d.execute('UPDATE item SET rev=rev+1 WHERE slot=?',(r[0][0],));self.assertEqual(commit(self.d,r),-1);self.assertEqual(state(self.d),(0,0,0));drain(self.d);self.assertEqual(state(self.d),(8,8,2))
 def test_dirty_before_cursor(self):drain(self.d);self.d.execute('UPDATE item SET rev=2 WHERE slot=0');self.assertEqual(state(self.d),(7,8,2));r=next_batch(self.d);self.assertEqual([(x[0],x[1]) for x in r],[(0,2)]);self.assertEqual(commit(self.d,r),1);self.assertEqual(state(self.d),(8,9,3));self.assertEqual(self.d.execute('SELECT count(*) FROM vec').fetchone()[0],8)
 def test_indexed_pending_selection(self):
  plan=' '.join(str(x[3]) for x in self.d.execute('EXPLAIN QUERY PLAN '+Q['next'],(4,)))
  self.assertIn('ix_dirty_slot',plan);self.assertNotIn('TEMP B-TREE',plan)
 def test_rollback_to_existing_model_uses_available_vector(self):
  drain(self.d);self.d.execute("UPDATE cfg SET engine='other',epoch=epoch+1");self.assertEqual(len(next_batch(self.d)),4);self.d.execute("UPDATE cfg SET engine='fixture-v1-l2-384',epoch=epoch+1");self.assertEqual(next_batch(self.d),[]);self.assertEqual(state(self.d),(8,8,2))
 def test_invalid_blob_constraint(self):r=next_batch(self.d)[0];self.assertEqual(self.d.execute(Q['put'],(b'bad',)+tuple(r)).rowcount,0);self.assertEqual(state(self.d),(0,0,0))
 def test_two_workers_same_snapshot(self):other=db(self.p);a=next_batch(self.d);b=next_batch(other);self.assertEqual(a,b);self.assertEqual(commit(self.d,a),4);self.assertEqual(commit(other,b),0);self.assertEqual(state(other),(4,4,1));other.close()
 def test_reopen_resumes_missing_only(self):commit(self.d,next_batch(self.d));self.d.close();self.d=db(self.p);self.assertEqual(next_batch(self.d)[0][0],4);drain(self.d);self.assertEqual(state(self.d),(8,8,2))
 def kill(self,where,expect):
  self.d.close();r=subprocess.run([sys.executable,str(pathlib.Path(__file__).resolve()),'crash',str(self.p),where],check=False);self.assertEqual(r.returncode,73);self.d=db(self.p);self.assertEqual(state(self.d),expect);drain(self.d);self.assertEqual(state(self.d),(8,8,2))
 def test_death_after_compute_before_write(self):self.kill('after_compute',(0,0,0))
 def test_death_between_vector_rows(self):self.kill('between_rows',(0,0,0))
 def test_death_after_checkpoint_before_commit(self):self.kill('after_checkpoint_before_commit',(0,0,0))
 def test_death_after_commit_before_return(self):self.kill('after_commit_before_return',(4,4,1))
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='crash':
  d=db(sys.argv[2]);rs=next_batch(d);list(map(synthetic,rs));stage=sys.argv[3];
  if stage=='after_compute':os._exit(73)
  commit(d,rs,stage);os._exit(74)
 else:
  if not EXPECTED<=Q.keys():raise AssertionError('Missing exact Android SQL statements for guarded queue')
  unittest.main(verbosity=2)
