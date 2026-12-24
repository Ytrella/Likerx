import json, tempfile, unittest
from pathlib import Path
from receipt_gate import Gates, int64_id, ready_from_verified_body

def body(n,app="lab-app",subject=None):
    b={"client_key":app,"event":"portability.download.ready","create_time":9,
       "content":json.dumps({"request_id":n})}
    if subject is not None:b["user_openid"]=subject
    return ready_from_verified_body(b)

class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.g=Gates(); self.g.fixture_grant("lab-app","A")
    def tearDown(self):
        self.g.db.close()
    def begin(self,k="i",sub="A"):
        return self.g.begin(k,"lab-app",sub,10)
    def signal(self,n,sub=None,now=20,app="lab-app"):
        return self.g.ready(*body(n,app,sub),now)
    def test_region_approval_scope_and_sandbox_block(self):
        for args in (dict(region="RU"),dict(region="unknown"),dict(approved=False),
                     dict(scoped=False),dict(sandbox=True)):
            with self.subTest(args=args):
                self.g.fixture_grant("lab-app","A",**args);self.assertEqual(self.begin(),"NO_SOURCE")
                self.assertEqual(self.signal(42),"DROP")
    def test_documented_ready_without_subject_can_match_prior_receipt(self):
        self.begin();self.assertEqual(self.g.bind_authoritative_receipt("i",42,11),"BOUND")
        self.assertEqual(self.signal(42),"CHECK_QUEUED");self.assertEqual(self.g.pending_checks(21),[("i","42")])
    def test_reordered_delivery_requires_authoritative_receipt(self):
        self.begin();self.assertEqual(self.signal(42),"QUARANTINE");self.assertEqual(self.g.pending_checks(21),[])
        self.assertEqual(self.g.bind_authoritative_receipt("i",42,25),"CHECK_QUEUED")
        self.assertEqual(self.signal(42,now=30),"DUPLICATE");self.assertEqual(len(self.g.pending_checks(31)),1)
    def test_forever_lost_response_never_recovered_by_guess(self):
        self.begin(); self.g.fixture_grant("lab-app","B");self.begin("j","B")
        for n in (41,42):self.assertEqual(self.signal(n),"QUARANTINE")
        self.assertEqual(self.g.pending_checks(30),[])
    def test_wrong_app_or_subject(self):
        self.begin();self.g.bind_authoritative_receipt("i",42,11)
        self.assertEqual(self.signal(42,sub="B"),"DROP");self.assertEqual(self.signal(42,app="other"),"DROP")
        self.assertEqual(self.g.pending_checks(21),[])
    def test_expiry_blocks_even_previously_queued(self):
        self.begin();self.g.bind_authoritative_receipt("i",42,11);self.signal(42)
        self.assertEqual(self.g.pending_checks(1000),[]);self.assertEqual(self.signal(42,now=1001),"DROP")
    def test_revoke_then_delayed_ready_or_response(self):
        self.begin();self.signal(42);self.g.disconnect("lab-app","A")
        self.assertEqual(self.signal(42),"DROP");self.assertEqual(self.g.bind_authoritative_receipt("i",42,21),"DROP")
        self.g.fixture_grant("lab-app","A");self.assertEqual(self.g.pending_checks(22),[])
    def test_different_generation_does_not_inherit_data(self):
        self.begin();self.g.bind_authoritative_receipt("i",42,11);self.signal(42)
        self.g.fixture_grant("lab-app","A");self.assertEqual(self.g.pending_checks(21),[])
        self.assertEqual(self.signal(42),"DROP")
    def test_quarantine_times_out_no_false_notification(self):
        self.begin();self.signal(42,now=20)
        self.assertEqual(self.g.bind_authoritative_receipt("i",42,921),"BOUND");self.assertEqual(self.g.pending_checks(922),[])
    def test_bounded_hold_and_int64(self):
        self.begin()
        for i in range(32):self.assertEqual(self.signal(2**53+i+1),"QUARANTINE")
        self.assertNotEqual(int64_id(2**53),int64_id(2**53+1));self.assertEqual(self.signal(2**53+33),"DROP_CAP")
        for x in (True,1.0,2**63,"12"):
            with self.assertRaises(ValueError):int64_id(x)
    def test_reopen_idempotency(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"test.sqlite";a=Gates(p);a.fixture_grant("lab-app","A");a.begin("i","lab-app","A",1)
            a.ready(*body(42),2);a.db.close();a=Gates(p)
            self.assertEqual(a.bind_authoritative_receipt("i",42,3),"CHECK_QUEUED");a.db.close();a=Gates(p)
            self.assertEqual(a.ready(*body(42),4),"DUPLICATE");self.assertEqual(a.pending_checks(5),[("i","42")]);a.db.close()
if __name__=="__main__":unittest.main()
