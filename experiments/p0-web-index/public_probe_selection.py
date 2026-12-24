"""Reproduce public-only exact ID selection; never queries TikTok or a search provider."""
import argparse, hashlib, json, re, urllib.request
from html.parser import HTMLParser
from urllib.parse import urlsplit
URL='https://meta.wikimedia.org/w/index.php?title=Social_media/Credits_and_attribution&oldid=30867562'
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args): raise RuntimeError('redirect refused')
class Links(HTMLParser):
    def __init__(self): super().__init__();self.ids=[]
    def handle_starttag(self,tag,attrs):
        if tag!='a': return
        u=urlsplit(dict(attrs).get('href',''));m=re.fullmatch(r'/@wikipedia/video/(\d{15,22})/?',u.path)
        if u.scheme=='https' and u.hostname in ('www.tiktok.com','tiktok.com') and m and m[1] not in self.ids:self.ids.append(m[1])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--public-ids',action='store_true'); a=p.parse_args()
    req=urllib.request.Request(URL,headers={'User-Agent':'LikerxResearch/0.1 (limited public source metadata audit)','Accept':'text/html'})
    with urllib.request.build_opener(NoRedirect).open(req,timeout=30) as r:
        assert r.status==200 and r.headers.get_content_type()=='text/html';raw=r.read(2000001);assert len(raw)<=2000000
    t=Links();t.feed(raw.decode());s=t.ids[:10]
    result={'document':URL,'document_sha256':hashlib.sha256(raw).hexdigest(),'distinct_public_ids':len(t.ids),'sample_count':len(s),'sample_id_digest':hashlib.sha256('\n'.join(s).encode()).hexdigest()}
    if a.public_ids: result['public_ids']=s
    print(json.dumps(result,indent=2))
