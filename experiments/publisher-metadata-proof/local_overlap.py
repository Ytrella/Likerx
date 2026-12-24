"""One publisher text GET, then local exact ID join. Outputs counts only, never raw IDs."""
import sys,json,re,zipfile,urllib.parse as P
from audit_sources import get,INDEX,Table
def postid(url):
 u=P.urlsplit(url)
 if u.scheme!='https' or u.hostname not in {'www.tiktok.com','tiktok.com','www.tiktokv.com','tiktokv.com'}:return None
 m=re.fullmatch(r'/(?:@[^/]+/video|share/video)/(\d{15,22})/?',u.path)
 return m.group(1) if m else None
def public_ids():
 t=Table();t.feed(get(INDEX,'text/html').decode());index={}
 for row in t.rows:
  if len(row)!=4 or not row[1]['text'].strip():continue
  for href in row[2]['href']:
   id=postid(href)
   if id:index.setdefault(id,set()).add(row[1]['text'].strip())
 return index
def local_ids(path):
 with zipfile.ZipFile(path) as z:
  js=[i for i in z.infolist() if i.filename.lower().endswith('.json') and i.file_size<=16*1024*1024]
  if len(js)!=1:raise ValueError('unexpected archive')
  root=json.loads(z.read(js[0]))
  categories=[v for k,v in root.items() if k.casefold().replace('favourites','favorites')=='likes and favorites']
  if len(categories)!=1:raise ValueError('category absent')
  ids=set();count=0
  def walk(v):
   nonlocal count
   if isinstance(v,dict):
    for k,item in v.items():
     if k.casefold()=='link' and isinstance(item,str):
      count+=1; id=postid(item)
      if id:ids.add(id)
     elif isinstance(item,(dict,list)):walk(item)
   elif isinstance(v,list):
    for item in v:walk(item)
  walk(categories[0]);return ids,count
if __name__=='__main__':
 pub=public_ids();ids,n=local_ids(sys.argv[1]);matches=ids&set(pub)
 print(json.dumps({'publisher_distinct_ids_with_titles':len(pub),'archive_link_fields':n,'archive_unique_parseable_ids':len(ids),'exact_matches':len(matches),'unambiguous_titles':sum(len(pub[i])==1 for i in matches),'network_requests_to_TikTok':0,'personal_ids_sent':0},indent=2))
