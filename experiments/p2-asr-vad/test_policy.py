import unittest
from selective import infer
class Policy(unittest.TestCase):
    def run_case(self,states,regions=((1,8),),words=('term','two')):
        count={'read':0,'asr':0}; i=iter(states)
        def state():
            try:self.last=next(i)
            except StopIteration:pass
            return self.last
        def read():count['read']+=1;return object()
        def asr(_):count['asr']+=1;return words
        status,_,called=infer(state,1,lambda _:regions,asr,read);return status,count['read'],count['asr'],called
    def test_gates_before_read(self):
        for st in ((1,0,1,1,0),(1,1,0,1,0),(1,1,1,0,0),(1,1,1,1,1),(2,1,1,1,0)):
            self.assertEqual(self.run_case([st]),('blocked',0,0,False))
    def test_secondary_signal_not_needed_no_media(self):
        def fail(*_):raise RuntimeError('unexpected source/decoder invocation')
        self.assertEqual(infer(fail,1,fail,fail,fail,needed=False),('not_needed',[],False))
    def test_no_speech(self):self.assertEqual(self.run_case([(1,1,1,1,0)],regions=[]),('no_speech',1,0,False))
    def test_withdraw_during_decode(self):
        yes=(1,1,1,1,0);self.assertEqual(self.run_case([yes,yes,yes,(1,0,1,1,0)]),('stale',1,1,True))
    def test_stale_after_read(self):
        self.assertEqual(self.run_case([(1,1,1,1,0),(2,1,1,1,0)]),('stale',1,0,False))
    def test_one_word_does_not_publish(self):self.assertEqual(self.run_case([(1,1,1,1,0)],words=['noise']),('low_signal',1,1,True))
    def test_success_is_candidate(self):self.assertEqual(self.run_case([(1,1,1,1,0)]),('candidate_unverified',1,1,True))
if __name__=='__main__':unittest.main()
