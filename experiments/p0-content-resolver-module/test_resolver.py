import json,os,tempfile,unittest
from pathlib import Path
from dataclasses import replace
from resolver import *
def policy(name='approved_local',**kw):
    return replace(Policy(name,'test-fixture-authorization','synthetic-internal','private_local_metadata',FIELDS,20,6,0,2000,0),**kw)
class Fake:
    revision='c'*64
    def __init__(self,fn):self.fn=fn;self.calls=0
    def lookup(self,k):self.calls+=1;return self.fn(k)
def hit(k,**vals):return Observation(k,'match',vals,'row:1')
def blocked(k):raise StopSource('403')
class Checks(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name);self.p=policy();self.r=Resolver(self.base/'db')
    def tearDown(self):self.r.close();self.tmp.cleanup()
    def bind(self,fn=lambda k:hit(k,caption='test text'),p=None):
        a=Fake(fn);self.r.bind(p or self.p,a);return a
    def enq(self,*keys,t=50):self.r.enqueue([(k,None) for k in keys],t)
    def step(self,t=50,s=None):return self.r.step(s or self.p.source,t)
    def reopen(self):
        self.r.close();self.r=Resolver(self.base/'db')
    def test_exact_no_coercion(self):
        a=self.bind();self.enq('1','01','12345678901234567890123456789012','1')
        for k in (1,True,' 1','١','１２','1e3','1'*33):
            with self.assertRaises(ValueError):self.enq('7',k)
        for _ in range(3):self.assertEqual(self.step(),'match')
        self.assertEqual(self.step(),'IDLE');self.assertEqual(a.calls,3)
    def test_link_reference_no_inferred_author(self):
        self.bind(lambda k:Observation(k,'missing',{},'no-match'));k='07'
        self.r.enqueue([(k,'https://www.tiktok.com/@dummy/video/07')],50);self.step()
        v=self.r.view(k,50);self.assertEqual(v['state'],'link_only_unknown');self.assertIsNone(v['fields']['author'])
        self.assertEqual(v['receipts'][0]['status'],'missing')
        for u in ['https://www.tiktok.com/@dummy/video/7','https://www.tiktok.com/@dummy/video/07?token=no','https://else.invalid/video/07','https://www.tiktok.com/video/0\t7']:
            with self.assertRaises(ValueError):self.r.enqueue([(k,u)],50)
    def test_ttl_miss_and_duplicate(self):
        a=self.bind(lambda k:hit(k,caption='A') if k=='1' else Observation(k,'missing',{},'no-match'))
        self.enq('1','2');self.step();self.step()
        self.enq('1','2',t=55);self.assertEqual(self.step(55),'IDLE');self.assertEqual(a.calls,2)
        self.enq('1','2',t=56);self.step(56);self.assertEqual(self.step(56),'IDLE');self.assertEqual(a.calls,3)
        v=self.r.view('1',70);self.assertIsNone(v['fields']['caption']);self.assertEqual(v['expired_receipts'],1)
        self.enq('1',t=70);self.step(70);self.assertEqual(self.r.view('1',70)['evidence']['caption']['expires'],90)
    def test_precedence_permission_and_revoke(self):
        p=policy('second',priority=2,allowed=('author','caption'),not_after=55)
        self.bind();self.bind(lambda k:hit(k,author='test',caption='other'),p)
        self.enq('1');self.step();self.step(s='second')
        v=self.r.view('1',50);self.assertEqual(v['evidence']['author']['source'],'second');self.assertEqual(v['fields']['caption'],'test text')
        self.assertEqual(v['evidence']['author']['expires'],55);self.assertEqual(v['evidence']['author']['permission'],p.permission)
        v=self.r.view('1',55);self.assertIsNone(v['fields']['author']);self.assertEqual(self.step(55,'second'),'EXPIRED')
        self.r.revoke(self.p.source);self.assertIsNone(self.r.view('1',55)['fields']['caption']);self.enq('1',t=55);self.assertEqual(self.step(55),'REVOKED')
        self.assertEqual(self.r.db.execute('select count(*) from cache').fetchone()[0],0)
    def test_scope_violation_and_wrong_id(self):
        for i,fn in enumerate([lambda k:hit(k,author='bad'),lambda k:hit('02',caption='x'),lambda k:Observation(k,'missing',{'caption':'x'},'bad')]):
            p=policy('s'+str(i),allowed=('caption',));self.bind(fn,p);self.enq('2');self.assertEqual(self.step(s=p.source),'INVALID_PROVENANCE')
    def test_source_stop_and_persistence(self):
        for ix,reason in enumerate(['403','429','CAPTCHA','DRM','401','SOURCE_ERROR']):
            p=policy('s'+str(ix))
            def stop(k,r=reason):raise StopSource(r)
            a=self.bind(stop,p);self.enq('1','2');self.assertEqual(self.step(s=p.source),reason)
            self.reopen();self.r.bind(p,a);self.enq('1','2','3')
            self.assertEqual(self.step(500,p.source),reason);self.assertEqual(a.calls,1)
    def test_per_source_rate_checkpoint_and_no_busy_retry(self):
        self.p=policy(interval=3);a=self.bind();p2=policy('b');b=self.bind(p=p2)
        self.enq('1','2');self.step();self.assertEqual(self.step(52),'RATE_WAIT')
        self.assertEqual(self.step(50,p2.source),'match')
        self.reopen();self.r.bind(self.p,a);self.r.bind(p2,b);self.assertEqual(self.step(52),'RATE_WAIT')
        self.assertEqual(self.step(53),'match');self.assertEqual(a.calls,2)
    def test_crash_after_claim_does_not_replay(self):
        def crash(k):raise KeyboardInterrupt()
        a=self.bind(crash);self.enq('1','2')
        with self.assertRaises(KeyboardInterrupt):self.step()
        self.reopen();self.r.bind(self.p,a);self.assertEqual(self.step(),'IN_FLIGHT')
        self.r.recover_interrupted();self.assertEqual(self.step(),'INTERRUPTED');self.assertEqual(a.calls,1)
    def test_jsonl_conflict_and_rebind_guard(self):
        f=self.base/'src';f.write_text('\n'.join(json.dumps(r) for r in [{'id':'1','caption':'a'},{'id':'1','caption':'a'},{'id':'1','caption':'b'},{'id':'2','title':None}]))
        a=JsonlSource(f,self.p,now=50);self.r.bind(self.p,a);self.assertEqual((a.duplicates,a.conflicts),(1,1))
        self.enq('1','2');self.assertEqual(self.step(),'conflict');self.assertEqual(self.step(),'match');self.assertEqual(self.r.view('1',51)['state'],'unknown')
        f.write_text('{"id":"1","title":"new"}');b=JsonlSource(f,self.p,now=50)
        with self.assertRaises(ValueError):self.r.bind(self.p,b)
        with self.assertRaises(ValueError):self.r.bind(replace(self.p,license='different'),a)
    def test_invalid_records_fail_closed(self):
        f=self.base/'src'
        for entry in ['{"id":1}','{"id":"1","id":"2"}','{"id":"1","cookie":"test"}','{"id":"1","media_ref":"https://example.invalid/file"}','{"id":"7","canonical_url":"https://www.tiktok.com/@a/video/70"}']:
            f.write_text(entry)
            with self.assertRaises(ValueError):JsonlSource(f,self.p,now=50)
        for p in [replace(self.p,license=''),replace(self.p,permission=''),replace(self.p,scope='public')]:
            with self.assertRaises(ValueError):self.bind(p=p)
    def test_preexisting_receipt_and_blocked_next_source_work(self):
        a=self.bind(lambda k: hit(k,title='ok') if k=='1' else blocked(k));self.enq('1','2','3')
        self.step();self.assertEqual(self.step(),'403');self.assertEqual(self.r.view('1',51)['fields']['title'],'ok')
        self.assertEqual(self.r.view('3',51)['state'],'unknown');self.assertEqual(a.calls,2)
    def test_new_snapshot_resets_values_not_rate_or_stop(self):
        path=self.base/'src';p=policy(interval=3)
        path.write_text('{"id":"1","caption":"first"}');a=JsonlSource(path,p,now=50);self.r.bind(p,a);self.enq('1');self.step()
        path.write_text('{"id":"1","title":"second"}');b=JsonlSource(path,p,now=50)
        self.r.replace_local_snapshot(p,b);self.assertIsNone(self.r.view('1',50)['fields']['caption'])
        self.assertEqual(self.step(51),'RATE_WAIT');self.step(53);self.assertEqual(self.r.view('1',53)['fields']['title'],'second')
        self.r.revoke(p.source)
        with self.assertRaises(ValueError):self.r.replace_local_snapshot(p,a)
    def test_editorial_distinct_and_authorization_expires_while_working(self):
        self.bind(lambda k:hit(k,editorial_context='Catalog note.'))
        self.enq('1','2');self.step()
        self.assertEqual(self.r.view('1',51)['state'],'editorial_only_original_unknown')
        self.assertIsNone(self.r.view('1',51)['fields']['caption'])
        self.assertEqual(self.r.step(self.p.source,1999,finish_clock=lambda:2000),'EXPIRED')
        self.assertEqual(self.r.view('2',2000)['receipts'],[])
    def test_prune_stale_payload_and_aggregate_cli(self):
        from run_local import run
        self.bind();self.enq('1');self.step();self.assertEqual(self.r.prune_expired(70),1)
        self.enq('1',t=70);self.assertEqual(self.step(70),'match')
        path=self.base/'fixture';path.write_text('{"id":"0099","caption":"private placeholder"}')
        req=self.base/'requests';req.write_text('{"id":"0099"}\n{"id":"19"}')
        pol=self.base/'policy';pol.write_text(pack(asdict(policy(not_after=9999999999))))
        out=run(path,req,pol,self.base/'cli-db');self.assertEqual(out['states'],{'metadata_partial':1,'unknown':1})
        self.assertEqual(out['field_proven_from_bound_source']['caption'],1);self.assertNotIn('private placeholder',pack(out));self.assertNotIn('0099',pack(out))
        out2=run(path,req,pol,self.base/'cli-db');self.assertEqual(out2['new_source_lookups'],0)
if __name__=='__main__':unittest.main()
