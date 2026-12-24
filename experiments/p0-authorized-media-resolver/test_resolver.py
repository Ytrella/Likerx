"""All post IDs and receipts fictional; files temporary, local, generated test vectors, silent. No network."""
import dataclasses,hashlib,json,os,pathlib,subprocess,tempfile,unittest
from resolver import Broker,Receipt,Block,parse,MAX_SIZE
A='a00000001';B='a00000002';C='a00000003';P=9_007_199_254_740_992; I=str(P);J=str(P+1)
def raw(*pairs):return json.dumps({'v':1,'items':[{'id':i,'key':k} for i,k in pairs]}).encode()
def receipt(pid=I,key=A,data=b'abc',**kw):
 return dataclasses.replace(Receipt(pid,key,hashlib.sha256(data).hexdigest(),len(data),'creator_master',1,True,True,None,False,'unknown',True),**kw)
class T(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.t.name);self.clock=[100];self.b=Broker(self.root,lambda:self.clock[0]);(self.root/A).write_bytes(b'abc');self.b.replace(receipt())
 def tearDown(self):self.b.close();self.t.cleanup()
 def deny(self,code,fn):
  with self.assertRaises(Block) as ex:fn()
  self.assertEqual(str(ex.exception),code)
 def test_strict_ids(self):
  a=parse(raw((I,A),(J,B)));self.assertEqual(set(a),{I,J})
  for i in [P,float(P),'１２','0','09','-1','9223372036854775808']:self.deny('BAD_MANIFEST',lambda:parse(raw((i,A))))
 def test_bad_keys_schema(self):
  for k in ['../x','https://example.invalid/x','file:///v','a00000001.mp4','A00000001']:self.deny('BAD_MANIFEST',lambda:parse(raw((I,k))))
  for v in [b'{"v":1,"v":1,"items":[]}',b'{"v":true,"items":[]}',b'{"v":1,"items":[],"rights":true}',b'{',b'x'*180000]:self.deny('BAD_MANIFEST',lambda:parse(v))
  self.deny('BAD_MANIFEST',lambda:parse(raw(*[(I,A)]*2001)))
 def test_untrusted_manifest_cannot_grant(self):
  self.assertEqual(self.b.classify(parse(raw((J,A))))[J],'NO_RECEIPT')
  self.deny('BAD_MANIFEST',lambda:parse(b'{"v":1,"items":[{"id":"1","key":"a00000001","rights":true}]}'))
 def test_ambiguity_duplicates_and_mismatch(self):
  self.assertEqual(self.b.classify(parse(raw((I,A),(I,A))))[I],'ELIGIBLE_LOCAL')
  self.assertEqual(self.b.classify(parse(raw((I,A),(I,B))))[I],'AMBIGUOUS')
  self.assertEqual(self.b.classify(parse(raw((I,B))))[I],'ID_FILE_MISMATCH')
 def test_no_filename_guess_or_cross_id_digest(self):
  self.deny('NO_RECEIPT',lambda:self.b.prepare(J,{A}));self.b.replace(receipt(J))
  with self.b.prepare(J,{A}) as h:self.assertEqual(h.read(3),b'abc')
 def test_scopes_and_status(self):
  for kwargs,want in [({'play':False},'NO_PLAY_SCOPE'),({'stage':False},'NO_STAGE_SCOPE'),({'local_grant':False},'NO_LOCAL_PERMISSION'),({'kind':'web_embed'},'UNSUPPORTED_SOURCE'),({'require_live':True,'remote':'removed'},'UPSTREAM_UNAVAILABLE'),({'require_live':True},'UPSTREAM_UNKNOWN')]:
   self.b.replace(receipt(**kwargs));self.deny(want,lambda:self.b.prepare(I,{A}))
 def test_owned_file_independent_of_online_absence(self):
  self.b.replace(receipt(remote='removed',require_live=False))
  with self.b.prepare(I,{A}) as h:self.assertEqual(h.read(3),b'abc')
 def test_missing_changed_symlink(self):
  (self.root/A).unlink();self.deny('FILE_UNAVAILABLE',lambda:self.b.prepare(I,{A}));(self.root/A).write_bytes(b'xyz');self.deny('DIGEST_MISMATCH',lambda:self.b.prepare(I,{A}))
  (self.root/A).unlink();(self.root/B).write_bytes(b'abc');(self.root/A).symlink_to(self.root/B);self.deny('FILE_UNAVAILABLE',lambda:self.b.prepare(I,{A}))
 def test_path_replacement_and_in_place_mutation(self):
  with self.b.prepare(I,{A}) as h:
   (self.root/B).write_bytes(b'not same');os.replace(self.root/B,self.root/A);(self.root/A).write_bytes(b'xyz');self.assertEqual(h.read(3),b'abc')
  self.deny('DIGEST_MISMATCH',lambda:self.b.prepare(I,{A}))
 def test_active_revoke_and_clock_rollback(self):
  self.b.replace(receipt(until=103))
  with self.b.prepare(I,{A}) as h:
   self.assertEqual(h.read(1),b'a');self.clock[0]=103;self.deny('EXPIRED',lambda:h.read(2));self.clock[0]=99;self.deny('EXPIRED',lambda:self.b.prepare(I,{A}))
  self.b.replace(receipt());h=self.b.prepare(I,{A});self.b.revoke(I);self.deny('REVOKED',lambda:h.read(1));h.close()
 def test_active_replacement(self):
  h=self.b.prepare(I,{A});self.b.replace(receipt());self.deny('STALE_LEASE',lambda:h.read(1));h.close()
 def test_state_revoke_during_staging(self):
  self.deny('REVOKED',lambda:self.b.prepare(I,{A},after_read=lambda:self.b.revoke(I)))
 def test_type_untrusted_size_and_pause(self):
  self.b.replace(receipt(size=MAX_SIZE+1));self.deny('SIZE_LIMIT',lambda:self.b.prepare(I,{A}))
  self.b.replace(receipt(size=2));self.deny('SIZE_MISMATCH',lambda:self.b.prepare(I,{A}))
  self.b.replace(receipt());self.deny('CANCELLED',lambda:self.b.prepare(I,{A},cancel=lambda:True))
 def test_scale(self):
  for n in (10,100,1000):
   pairs=[]
   for i in range(n):
    pid=str(P+10000+i);g=i%10;pairs.append((pid,B if g==5 else A))
    if g==4:continue
    rr=receipt(pid,kind='official_saved_copy' if g==1 else 'creator_master',until=100 if g==3 else None,local_grant=g!=6,require_live=g in (7,9),remote='removed' if g==7 else 'unknown')
    self.b.replace(rr)
    if g==2:self.b.revoke(pid)
    if g==8:pairs.append((pid,B))
   statuses=self.b.classify(parse(raw(*pairs)));self.assertEqual(len(statuses),n)
   from collections import Counter
   expected={k:n//10 for k in ('REVOKED','EXPIRED','NO_RECEIPT','ID_FILE_MISMATCH','NO_LOCAL_PERMISSION','UPSTREAM_UNAVAILABLE','AMBIGUOUS','UPSTREAM_UNKNOWN')};expected['ELIGIBLE_LOCAL']=n//5;self.assertEqual(dict(Counter(statuses.values())),expected)
   self.assertEqual(self.b.opens,0);print('SYNTHETIC manifest IDs',n,'eligible slots',n//5,'not eligible',n*4//5,'file opens',self.b.opens,flush=True)
 def test_seek_and_concurrency(self):
  with self.b.prepare(I,{A}) as h:
   self.deny('BUSY',lambda:self.b.prepare(I,{A}));h.seek(2);self.assertEqual(h.read(4),b'c');self.deny('BAD_READ',lambda:h.seek(4))
 def test_unknown_time(self):
  self.clock[0]=0;self.deny('TIME_UNKNOWN',lambda:self.b.prepare(I,{A}))
 def test_policy_is_not_decoder(self):
  with self.b.prepare(I,{A}) as h:data=h.read(3)
  q=subprocess.run(['ffprobe','-v','error','-protocol_whitelist','pipe','-show_entries','stream=codec_type','pipe:0'],input=data,capture_output=True)
  self.assertNotEqual(q.returncode,0)
 def test_one_actual_silent_fixture(self):
  f=self.root/C
  # Test signal only: two black 32x32 frames, no audio source, never posted, never rendered to a user.
  subprocess.run(['ffmpeg','-v','error','-nostdin','-f','lavfi','-i','color=c=black:s=32x32:r=2','-frames:v','2','-an','-c:v','mpeg4','-threads','1','-f','mp4',str(f)],check=True)
  data=f.read_bytes();self.b.replace(receipt(J,C,data,kind='creator_master'));self.assertEqual(self.b.classify(parse(raw((J,C))))[J],'ELIGIBLE_LOCAL')
  with self.b.prepare(J,{C}) as h:
   out=h.read(65536);self.assertEqual(out,data)
  p=subprocess.run(['ffprobe','-v','error','-protocol_whitelist','pipe','-show_entries','stream=codec_type,codec_name,width,height,nb_frames','-of','json','pipe:0'],input=out,capture_output=True,check=True)
  streams=json.loads(p.stdout)['streams'];self.assertEqual(len(streams),1);self.assertEqual((streams[0]['codec_type'],streams[0]['width'],streams[0]['height'],streams[0]['nb_frames']),('video',32,32,'2'))
  d=subprocess.run(['ffmpeg','-nostdin','-v','error','-protocol_whitelist','pipe','-i','pipe:0','-map','0:v:0','-an','-threads','1','-f','framehash','-hash','sha256','pipe:1'],input=out,check=True,capture_output=True)
  self.assertEqual(len([line for line in d.stdout.splitlines() if line.startswith(b'0,')]),2)
  print('ACTUAL local technical file only:',len(data),'bytes; offline ffprobe 1 video stream + ffmpeg 2 frames decoded to checksums; 0 audio; no TikTok post',flush=True)
if __name__=='__main__':unittest.main(verbosity=2)
