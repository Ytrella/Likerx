import copy,json,os,subprocess,sys,tempfile,time,unittest
from pathlib import Path
from reconcile import Book,scope,check,sha,pack,MAX_ROWS
from fixtures import S,present,ident,snapshot,write_demo
from local_source import apply,unique
class Cases(unittest.TestCase):
    def setUp(self):
        self.dir=tempfile.TemporaryDirectory();self.path=Path(self.dir.name)/"tmp.db";self.now=100;self.b=Book(self.path,lambda:self.now)
    def tearDown(self):self.b.close();self.dir.cleanup()
    def prepare(self,rows,seq=1,grant=True,pin=True,**kw):
        m,ps=snapshot(lambda:iter(rows),seq,**kw)
        if grant:self.b.install(m["scope"],"explicit_fixture",1000,[sha(m)] if pin else [])
        return m,list(ps())
    def commit(self,rows,seq=1,**kw):
        m,ps=self.prepare(rows,seq,**kw);r=self.b.begin(m)
        for p in ps:self.b.page(r,p)
        return self.b.finish(r)
    def test_partial_regional_filtered_untrusted_no_absence(self):
        self.commit([present(0),present(1)])
        for seq,kwargs in enumerate(({"mode":"partial"},{"region":"eu"},{"filter":"recent_30d"},{"pin":False}),2):
            d=self.commit([],seq,**kwargs)
            self.assertEqual((d["mode"],d["removed"]),("partial",0))
            x=self.b.view(S,ident(0));self.assertEqual((x["last_known"],x["current"]),("present","unknown"))
        self.assertEqual(self.commit([],6)["removed"],2)
    def test_tombstones_need_origin_authority_and_contiguity(self):
        self.commit([present(0)]);t={"id":ident(0),"op":"removed"}
        m,ps=self.prepare([t],2,mode="delta",base="wrong")
        with self.assertRaises(ValueError):self.b.begin(m)
        for n,kw in ((3,{"pin":False}),(4,{"region":"another"})):
            m,ps=self.prepare([t],n,mode="delta",base="fixture-r1",**kw);r=self.b.begin(m)
            with self.assertRaises(ValueError):self.b.page(r,ps[0])
            self.b.abort(r)
        z=self.commit([t],5,mode="delta",base="fixture-r1");self.assertEqual(z["removed"],1)
        self.assertEqual(self.b.view(S,ident(0))["current"],"removed")
        self.assertEqual(self.commit([t],6,mode="delta",base="fixture-r5")["removed"],0)
    def test_partial_adds_no_invented_action_or_publication_date(self):
        raw="2024-10-10 13:45:21";date={"field":"source_observed_at","raw":raw}
        self.commit([present(0,date)],mode="partial");self.assertEqual(self.b.view(S,ident(0))["source_date"],date)
        self.commit([present(0)],2);self.assertEqual(self.b.view(S,ident(0))["source_date"],date)
        self.commit([],3);self.assertIsNone(self.b.view(S,ident(0))["source_date"])
        self.commit([present(0)],4);self.assertIsNone(self.b.view(S,ident(0))["source_date"])
        self.assertEqual(len(list(self.b.db.execute("SELECT * FROM audit"))),3)
    def test_kind_scope_isolation_collections_accounts_origins(self):
        scopes=[S,scope("fixture","other","likes"),scope("other","owner_a","likes"),scope("fixture","owner_a","favorites"),
                scope("fixture","owner_a","collection","stable_A"),scope("fixture","owner_a","collection","stable_B")]
        for sc in scopes:self.commit([present(2)],sc=sc)
        self.commit([],2,sc=scopes[-1])
        self.assertEqual([self.b.view(sc,ident(2))["current"] for sc in scopes],["present"]*5+["removed"])
    def test_dates_must_match_source_kind_and_valid_calendar(self):
        for row in (present(0,{"field":"published_at","raw":"2020-01-01"}),
                    present(0,{"field":"liked_at","raw":"2020-02-31"})):
            m,ps=self.prepare([row],1 if row["date"]["field"]=="published_at" else 2);r=self.b.begin(m)
            with self.assertRaises(ValueError):self.b.page(r,ps[0])
            self.b.abort(r)
    def test_exact_id_never_number_and_leading_zeros(self):
        self.commit([{"op":"present","id":s} for s in ["1","01","12345678901234567890123456789012"]])
        self.assertEqual(list(self.b.resolver_ids(S)),[("01",None),("1",None),("12345678901234567890123456789012",None)])
        for n,k in enumerate([3,True,"３","١","1.0","1"*33],2):
            m,ps=self.prepare([{"op":"present","id":k}],n);r=self.b.begin(m)
            with self.assertRaises(ValueError):self.b.page(r,ps[0])
            self.b.abort(r)
    def test_history_is_per_watch_event_and_immutable(self):
        sc=scope("fixture","owner_a","history")
        a=dict(present(1,{"field":"watched_at","raw":"2020-01-01T10:00:00+02:00"}),event="visit_1")
        b=dict(a,event="visit_2")
        self.assertEqual(self.commit([a,b,a],sc=sc)["history_new"],2)
        self.assertEqual(self.commit([],2,sc=sc)["removed"],0)
        self.assertEqual(self.commit([a,b],3,sc=sc)["history_new"],0)
        m,ps=self.prepare([dict(a,id=ident(2))],4,sc=sc);r=self.b.begin(m);self.b.page(r,ps[0])
        with self.assertRaises(ValueError):self.b.finish(r)
        self.b.abort(r);self.assertEqual(len(list(self.b.history(sc))),2)
        for n,row in enumerate((dict(a,op="removed"),present(1)),5):
            m,ps=self.prepare([row],n,sc=sc);r=self.b.begin(m)
            with self.assertRaises(ValueError):self.b.page(r,ps[0])
            self.b.abort(r)
        self.assertEqual(list(self.b.resolver_ids(sc)),[(ident(1),None)])
    def test_interrupted_restart_exact_cursor_and_same_page_replay(self):
        m,ps=self.prepare([present(i) for i in range(5)],size=2);r=self.b.begin(m)
        self.b.page(r,ps[0]);self.assertEqual(list(self.b.resolver_ids(S)),[])
        self.b.close();self.b=Book(self.path,lambda:self.now);self.assertEqual(self.b.begin(m),r)
        self.assertEqual(self.b.checkpoint(r)["next"],"p1");self.assertEqual(self.b.page(r,ps[0]),"duplicate_page")
        for p in ps[1:]:self.b.page(r,p)
        self.assertEqual(self.b.finish(r)["added"],5)
    def test_page_chain_missing_duplicate_mutation_cycle_cross_partition(self):
        m,ps=self.prepare([present(i) for i in range(6)],size=2);r=self.b.begin(m)
        with self.assertRaises(ValueError):self.b.page(r,ps[1])
        self.b.page(r,ps[0])
        p=copy.deepcopy(ps[0]);p["rows"][0]=present(99)
        with self.assertRaises(ValueError):self.b.page(r,p)
        for p in (dict(ps[1],next="p1"),dict(ps[1],rev="other"),dict(ps[1],scope=scope("fixture","other","likes")),dict(ps[1],region="other")):
            with self.assertRaises(ValueError):self.b.page(r,p)
        with self.assertRaises(ValueError):self.b.finish(r)
        self.assertEqual(list(self.b.resolver_ids(S)),[])
    def test_digest_mismatch_and_truncation_cannot_remove(self):
        self.commit([present(8)])
        m,ps=self.prepare([present(2),present(3)],2,size=1);r=self.b.begin(m)
        self.b.page(r,dict(ps[0],next=None))
        with self.assertRaises(ValueError):self.b.finish(r)
        self.b.abort(r)
        m,ps=self.prepare([present(2)],3);r=self.b.begin(m)
        self.b.page(r,dict(ps[0],rows=[present(9)]))
        with self.assertRaises(ValueError):self.b.finish(r)
        self.assertEqual(self.b.view(S,ident(8))["last_known"],"present")
    def test_conflicting_duplicate_checks(self):
        m,ps=self.prepare([present(1),present(1,{"field":"liked_at","raw":"2020-01-01"})],size=1);r=self.b.begin(m)
        self.b.page(r,ps[0])
        with self.assertRaises(ValueError):self.b.page(r,ps[1])
        self.b.abort(r);d=self.commit([present(1),present(1)],2);self.assertEqual(d["added"],1)
    def test_expired_cursor_410_requires_fresh_revision(self):
        self.commit([present(1)])
        m,ps=self.prepare([present(2),present(3)],2,lease=110,size=1);r=self.b.begin(m);self.b.page(r,ps[0])
        self.now=110
        with self.assertRaises(ValueError):self.b.page(r,ps[1])
        self.assertEqual(self.b.reap_expired(),1)
        self.assertEqual(self.b.view(S,ident(1))["current"],"unknown")
        with self.assertRaises(ValueError):self.b.begin(m)
        m,ps=self.prepare([],3);r=self.b.begin(m);self.b.abort(r,"410")
        with self.assertRaises(ValueError):self.b.page(r,ps[0])
        self.assertEqual(self.commit([present(1)],4)["removed"],0)
    def test_permissions_do_not_come_from_source_revoke_purge(self):
        m,ps=self.prepare([present(1)],grant=False)
        with self.assertRaises(ValueError):self.b.begin(m)
        self.b.install(S,"explicit_fixture",1000,[sha(m)]);r=self.b.begin(m);self.b.page(r,ps[0]);self.b.revoke(S)
        with self.assertRaises(ValueError):self.b.finish(r)
        with self.assertRaises(ValueError):self.b.view(S,ident(1))
        self.b.purge(S)
        self.assertFalse(any(self.b.db.execute("SELECT 1 FROM runs")))
    def test_expiry_mid_finalize_rolls_back(self):
        m,ps=self.prepare([present(1)],lease=105);r=self.b.begin(m);self.b.page(r,ps[0])
        it=iter([100,100,100,106,106]);self.b.clock=lambda:next(it,106)
        with self.assertRaises(ValueError):self.b.finish(r)
        self.assertEqual(self.b.db.execute("SELECT count(*) FROM members").fetchone()[0],0)
    def test_network_stop_codes_no_unlike(self):
        self.commit([present(1)])
        for n,why in enumerate(["401","403","429","DRM","CAPTCHA","SOURCE_ERROR"],2):
            m,ps=self.prepare([],n);r=self.b.begin(m);self.b.abort(r,why)
            with self.assertRaises(ValueError):self.b.finish(r)
        x=self.b.view(S,ident(1));self.assertEqual((x["current"],x["last_known"]),("unknown","present"))
    def test_stale_sequence_duplicate_revision_and_limits(self):
        self.commit([present(2)],4)
        for m in [self.prepare([],3)[0],self.prepare([],5,rev="fixture-r4")[0],dict(self.prepare([],6)[0],rows=MAX_ROWS+1)]:
            with self.assertRaises(ValueError):self.b.begin(m)
    def test_local_cli_demo_and_replay(self):
        folder=Path(self.dir.name)/"demo";write_demo(folder,int(time.time()));db=Path(self.dir.name)/"demo.db"
        def call(n):
            cmd=[sys.executable,str(Path(__file__).parent/"local_source.py"),"--db",str(db),"--grant",str(folder/"fixture-grant.json"),"--source",str(folder/f"fixture-r{n}.ndjson")]
            return json.loads(subprocess.check_output(cmd))
        self.assertEqual(call(1)["added"],10);self.assertEqual(call(2)["mode"],"partial")
        self.assertEqual(call(3)["removed"],1);self.assertEqual(call(3)["status"],"already_committed")
    def test_absent_never_seen_is_not_a_reported_unlike(self):
        self.commit([present(1)])
        self.assertEqual(self.b.view(S,ident(2))["current"],"absent")
        out=self.commit([{"op":"removed","id":ident(2)}],2,mode="delta",base="fixture-r1")
        self.assertEqual((out["removed"],out["absent_without_baseline"]),(0,1))
    def test_revocation_stops_stream_between_batches_and_within_batch(self):
        self.commit([present(i) for i in range(300)])
        it=self.b.resolver_ids(S);next(it)
        remote=Book(self.path,lambda:self.now)
        try:remote.revoke(S)
        finally:remote.close()
        with self.assertRaises(ValueError):next(it)
    def test_randomized_reference_trace(self):
        import random
        rng=random.Random(728);cur=set();seq=0
        for seq in range(1,51):
            chosen=set(rng.sample(range(40),rng.randrange(25)))
            mode=rng.choice(["complete","partial","regional"])
            after=chosen if mode=="complete" else cur|chosen
            out=self.commit([present(i) for i in sorted(chosen)],seq,mode=("complete" if mode=="regional" else mode),region=("east" if mode=="regional" else "global"))
            self.assertEqual((out["added"],out["removed"]),(len(after-cur),len(cur-after)))
            self.assertEqual({k for k,_ in self.b.resolver_ids(S)},{ident(i) for i in after});cur=after
    def test_result_compatible_with_existing_resolver(self):
        adjacent=Path(__file__).resolve().parents[1]/"p0-content-resolver-module"
        if not (adjacent/"resolver.py").is_file():self.skipTest("sibling resolver checkout not present")
        sys.path.insert(0,str(adjacent))
        try:
            from resolver import Resolver
            self.commit([present(1),present(4)]);dest=Resolver(Path(self.dir.name)/"resolver.db")
            try:
                dest.enqueue(self.b.resolver_ids(S),100)
                self.assertEqual(dest.view(ident(1),100)["state"],"unknown");self.assertIsNone(dest.view(ident(4),100)["fields"]["published_at"])
            finally:dest.close()
        finally:sys.path.pop(0)
if __name__=="__main__":unittest.main()
