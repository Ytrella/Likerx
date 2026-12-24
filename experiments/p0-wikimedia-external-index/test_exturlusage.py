import unittest
from probe_exturlusage import kind,stats
class TestLinkCounter(unittest.TestCase):
 def setUp(self):self.a='0'*18+'1';self.b='0'*18+'2'
 def row(self,path,p=1):return {'url':'https://www.tiktok.com'+path,'ns':0,'pageid':p,'title':'synthetic'}
 def test_no_resolve(self):
  for p,g in [('/@profile','profile_only'),('/t/example','short_link'),('/@profile/photo/'+self.a,'other_or_noncanonical'),('/@p/video/99499','other_or_noncanonical')]:
   self.assertEqual(kind(self.row(p)),(g,None,None))
 def test_collisions(self):
  p='/video/'
  r=stats([self.row('/@x'+p+self.a),self.row('/@y'+p+self.a,2),self.row('/@x'+p+self.b),self.row('/@profile')])
  for k,n in [('raw_rows',4),('exact_id_rows',3),('distinct_exact_ids_with_page_provenance',2),('IDs_cited_by_multiple_articles',1),('articles_citing_multiple_IDs',1),('IDs_with_multiple_URL_handles',1),('duplicates_beyond_unique_id',1)]:self.assertEqual(r[k],n)
 def test_no_tracking_or_untrusted_host(self):
  self.assertEqual(kind(self.row('/@safe/video/'+self.a+'?private=strip'))[1],self.a)
  self.assertEqual(kind({'url':'https://www.tiktok.com.untrusted.example/@a/video/'+self.a})[0],'outside_scope')
  self.assertEqual(kind({'url':'https://user:pass@www.tiktok.com/@a/video/'+self.a})[0],'outside_scope')
 def test_missing_provenance(self):
  r=self.row('/@p/video/'+self.a);del r['pageid']
  out=stats([r]);self.assertEqual(out['exact_id_rows'],1);self.assertEqual(out['distinct_exact_ids_with_page_provenance'],0)
if __name__=='__main__':unittest.main()
