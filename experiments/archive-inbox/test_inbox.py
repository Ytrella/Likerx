"""Generated, deterministic local fixtures only; never opens a real TikTok archive."""
import io, pathlib, sqlite3, tempfile, unittest, zipfile
from inbox import Inbox, LocalTree, Crash

def make(tag='A', members=None):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:
        for name,data in (members or [('fixture.json','{"laboratory":"'+tag+'"}')]):
            i=zipfile.ZipInfo(name, (2020,1,1,0,0,0)); i.compress_type=zipfile.ZIP_STORED
            z.writestr(i,data)
    return buf.getvalue()

class Lab(unittest.TestCase):
 def setUp(self):
    self.t=tempfile.TemporaryDirectory(); self.base=pathlib.Path(self.t.name); self.d=self.base/'chosen';self.d.mkdir();self.tree=LocalTree(self.d);self.path=self.base/'ledger.sqlite';self.db=Inbox(self.path)
 def tearDown(self): self.db.close();self.t.cleanup()
 def put(self, name='in.zip', data=None): (self.d/name).write_bytes(make() if data is None else data)
 def s(self,n=0,**kw): return self.db.scan(self.tree,n,**kw)
 def ready(self,n=0):self.s(n);return self.s(n+30)
 def dispatch(self,**kw):return self.db.dispatch(self.tree,**kw)
 def restart(self):self.db.close();self.db=Inbox(self.path)
 def test_01_discovery_two_observations(self):self.put();self.s(0);self.assertEqual(self.db.counts(),(0,0));self.s(29);self.assertEqual(self.db.counts(),(0,0));self.s(30);self.assertEqual(self.db.counts(),(1,0));self.dispatch();self.assertEqual(self.db.counts(),(0,1))
 def test_02_only_direct_non_symlink_zip(self):
    self.put('x.zip.part');self.put('other.txt');(self.d/'subdir').mkdir();(self.d/'subdir'/'x.zip').write_bytes(make());outside=self.base/'private.zip';outside.write_bytes(make());(self.d/'symlink.zip').symlink_to(outside);self.ready();self.assertEqual(self.tree.opens,0);self.assertEqual(self.db.counts(),(0,0))
 def test_03_partial_flag_prevents_open(self):self.put();self.tree.partial.add('in.zip');self.ready();self.assertEqual(self.tree.opens,0);self.tree.partial.clear();self.ready(50);self.assertEqual(self.db.counts(),(1,0))
 def test_04_incomplete_zip_then_complete(self):self.put(data=make()[:-12]);self.ready();self.assertEqual(self.db.counts(),(0,0));self.put();self.ready(60);self.dispatch();self.assertEqual(self.db.counts(),(0,1))
 def test_05_duplicate_copy_and_rename(self):self.put();self.ready();self.dispatch();self.put('copy.zip');(self.d/'in.zip').rename(self.d/'renamed.zip');self.ready(60);self.dispatch();self.assertEqual(self.db.counts(),(0,1))
 def test_06_same_size_same_mtime_different_bytes(self):
    import os
    self.put(data=make('A'));self.s(0);mtime=(self.d/'in.zip').stat().st_mtime_ns;self.put(data=make('B'));os.utime(self.d/'in.zip',ns=(mtime,mtime));self.s(30);self.assertEqual(self.db.counts(),(0,0));self.s(60);self.dispatch();self.assertEqual(self.db.counts(),(0,1))
 def test_07_unknown_size_bounded_stream(self):self.put();self.tree.unknown_size=True;self.ready();self.dispatch();self.assertEqual(self.db.counts(),(0,1))
 def test_08_known_size_limit_skips_before_open(self):self.put(data=b'X'*(2*1024*1024+1));self.ready();self.assertEqual(self.tree.opens,0);self.assertEqual(self.db.counts(),(0,0))
 def test_09_unknown_size_limit(self):self.put(data=b'X'*(2*1024*1024+1));self.tree.unknown_size=True;self.ready();self.assertGreater(self.tree.opens,0);self.assertEqual(self.db.counts(),(0,0))
 def test_10_corrupt_crc_rejected(self):self.put(data=make().replace(b'laboratory',b'laboratorz',1));self.ready();self.assertEqual(self.db.counts(),(0,0))
 def test_11_unrelated_zip_and_path_ignored(self):self.put('notjson.zip',make(members=[('note.txt','x')]));self.put('folder.zip',make(members=[('dir/fixture.json','{}')]));self.put('two.zip',make(members=[('a.json','{}'),('b.json','{}')]));self.ready();self.assertEqual(self.db.counts(),(0,0))
 def test_12_same_locator_mutated_before_dispatch(self):self.put();self.ready();self.put(data=make('B'));self.dispatch();self.assertEqual(self.db.counts(),(0,0));self.ready(60);self.dispatch();self.assertEqual(self.db.counts(),(0,1))
 def test_13_removed_before_dispatch(self):self.put();self.ready();(self.d/'in.zip').unlink();self.dispatch();self.assertEqual(self.db.counts(),(0,0))
 def test_14_crash_before_enqueue(self):
    self.put();self.s(0)
    with self.assertRaises(Crash):self.s(30,crash='before_enqueue')
    self.restart();self.assertEqual(self.db.counts(),(0,0));self.s(40);self.dispatch();self.assertEqual(self.db.counts(),(0,1))
 def test_15_crash_after_enqueue(self):
    self.put();self.s(0)
    with self.assertRaises(Crash):self.s(30,crash='after_enqueue')
    self.restart();self.assertEqual(self.db.counts(),(1,0));self.dispatch();self.assertEqual(self.db.counts(),(0,1))
 def test_16_crash_after_recipient_commit_before_ack(self):
    self.put();self.ready();
    with self.assertRaises(Crash):self.dispatch(crash='after_accept')
    self.restart();self.assertEqual(self.db.counts(),(1,1));self.dispatch();self.assertEqual(self.db.counts(),(0,1))
 def test_17_revoked_before_dispatch(self):self.put();self.ready();opens=self.tree.opens;self.tree.revoked=True;self.assertEqual(self.dispatch(),'NEEDS_GRANT');self.assertEqual(self.db.counts(),(0,0));self.tree.revoked=False;self.restart();self.assertEqual(self.s(90),'PAUSED');self.assertEqual(self.tree.opens,opens);self.db.regrant();self.ready(100);self.dispatch();self.assertEqual(self.db.counts(),(0,1))
 def test_18_clock_rollback_resets_window(self):self.put();self.s(100);self.s(20);self.s(49);self.assertEqual(self.db.counts(),(0,0));self.s(50);self.assertEqual(self.db.counts(),(1,0))
 def test_19_byte_updated_export_not_semantic_duplicate(self):self.put();self.ready();self.dispatch();self.put(data=make('B'));self.ready(60);self.dispatch();self.assertEqual(self.db.counts(),(0,2))
 def test_20_missing_is_not_unlike(self):self.put();self.ready();self.dispatch();(self.d/'in.zip').unlink();self.s(120);self.assertEqual(self.db.counts(),(0,1))
 def test_21_unstable_during_read(self):self.put();self.tree.changed_after_read=True;self.ready();self.assertEqual(self.db.counts(),(0,0))
 def test_22_overfull_directory_is_explicit(self):
    for i in range(33):self.put(str(i)+'.zip')
    self.assertEqual(self.s(),'TOO_MANY');self.assertEqual(self.tree.opens,0)
 def test_23_disconnect_no_future_reads(self):self.put();self.s(0);self.db.disable();opens=self.tree.opens;self.assertEqual(self.s(60),'PAUSED');self.assertEqual(self.tree.opens,opens);self.db.regrant();self.ready(100);self.assertEqual(self.db.counts(),(1,0))
 def test_24_valid_non_export_remains_only_candidate(self):self.put(data=make(members=[('unrelated.json','{"hello":true}')]));self.ready();self.assertEqual(self.db.counts(),(1,0))  # Deliberately no downstream TikTok-schema claim

 def test_25_stable_valid_intermediate_is_not_finality_proof(self):
    self.put(data=make('A'));self.ready();self.dispatch();self.put(data=make('B'));self.ready(120);self.dispatch();self.assertEqual(self.db.counts(),(0,2))  # Two valid observations do not prove the producer is finished forever.
 def _kill(self,stage,which):
    import subprocess, sys
    self.put();self.s(0);self.db.close()
    code="""import os,sys;from inbox import Inbox,LocalTree; d=Inbox(sys.argv[1]);t=LocalTree(sys.argv[2]);kill=lambda p:os._exit(91) if p==sys.argv[3] else None;d.scan(t,30,crash=kill);d.dispatch(t,crash=kill);os._exit(92)"""
    r=subprocess.run([sys.executable,'-c',code,str(self.path),str(self.d),stage],cwd=pathlib.Path(__file__).parent,check=False)
    self.db=Inbox(self.path);self.assertEqual(r.returncode,91);self.assertEqual(self.db.counts(),which);self.s(40);self.dispatch();self.assertEqual(self.db.counts(),(0,1))
 def test_26_host_process_dies_inside_enqueue_transaction(self):self._kill('after_insert_before_commit',(0,0))
 def test_27_host_process_dies_after_enqueue_commit(self):self._kill('after_enqueue',(1,0))
 def test_28_host_process_dies_after_recipient_commit(self):self._kill('after_accept',(1,1))

if __name__=='__main__':unittest.main(verbosity=2)
