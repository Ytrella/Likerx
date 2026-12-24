"""One read-only Wikimedia Action API, one wiki, no user list, no article text, no TikTok/media/embedded calls.
API/user-agent policies: https://www.mediawiki.org/wiki/API:Etiquette ; https://www.mediawiki.org/wiki/API:Exturlusage .
Print public aggregate counts only. No entry, title, URL, ID, or continuation token saved.
"""
import collections, datetime, hashlib, json, re, time
import urllib.error as E, urllib.parse as P, urllib.request as U
HOST='en.wikipedia.org'
PATH='/w/api.php'
# Scope explicitly: canonical https @-prefixed URLs on www; profile/no id remain in denominator.
BASE=dict(action='query',format='json',formatversion='2',list='exturlusage',euprop='ids|title|url',eunamespace='0',euquery='www.tiktok.com/@',euprotocol='https',maxlag='5')
USER_AGENT='LikerxResearch/0.1 (+https://likerx-7xf4.smilingporcupine64.chatgpt.site; public-link catalogue study)'
class NoRedirects(U.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):raise ValueError('redirect_stop')
def kind(row):
 try:
  u=P.urlsplit(row['url'])
  if u.scheme!='https' or u.hostname!='www.tiktok.com' or u.username is not None or u.password is not None or u.port is not None:return 'outside_scope',None,None
  if u.path.startswith('/t/'):return 'short_link',None,None
  m=re.fullmatch(r'/@([a-zA-Z0-9._-]{1,90})/video/([0-9]{15,22})/?',u.path)
  if not m:
   if re.fullmatch(r'/@[a-zA-Z0-9._-]{1,90}/?',u.path):return 'profile_only',None,None
   return 'other_or_noncanonical',None,None
  return 'exact_video_id',m[2],m[1].casefold()
 except (ValueError, KeyError, TypeError):return 'invalid_url',None,None
def stats(rows):
 c=collections.Counter(); per=collections.defaultdict(set); handles=collections.defaultdict(set); pages=collections.defaultdict(set); exact=0; validprov=0
 for r in rows:
  group,i,h=kind(r);c[group]+=1
  if i is None:continue
  exact+=1
  if type(r.get('pageid')) is not int or r['pageid']<=0 or r.get('ns')!=0 or not r.get('title'):continue
  validprov+=1; per[i].add(r['pageid']);handles[i].add(h);pages[r['pageid']].add(i)
 return {'raw_rows':len(rows),'raw_type_counts':dict(c),'exact_id_rows':exact,'exact_rows_with_article_title_pageid_ns0':validprov,'distinct_exact_ids_with_page_provenance':len(per),'distinct_citing_articles':len(pages),'distinct_id_article_pairs':sum(map(len,per.values())),'IDs_cited_by_multiple_articles':sum(len(s)>1 for s in per.values()),'articles_citing_multiple_IDs':sum(len(s)>1 for s in pages.values()),'IDs_with_multiple_URL_handles':sum(len(s)>1 for s in handles.values()),'duplicates_beyond_unique_id':validprov-len(per)}
def run():
 start=time.monotonic(); client=U.build_opener(NoRedirects); cont={}; tokens=set(); results={}; pages=[]; rows=[]; respbytes=[]; stop=None; status=None
 for stage in [10,100,1000]:
  while len(rows)<stage:
   batchlen=min(stage-len(rows),500)
   if pages:time.sleep(2.0)
   if len(pages)>=16:stop='request_budget';break
   url='https://'+HOST+PATH+'?'+P.urlencode(dict(BASE,eulimit=batchlen,**cont))
   try:
    with client.open(U.Request(url,headers={'User-Agent':USER_AGENT,'Accept':'application/json'}),timeout=24) as r:
     status=r.status
     if r.headers.get_content_type()!='application/json':stop='non_json_stop';break
     b=r.read(1500001)
     if len(b)>1500000:stop='body_too_large';break
    data=json.loads(b)
   except E.HTTPError as e:stop='http_'+str(e.code);status=e.code;break
   except Exception as e:stop='transport_'+type(e).__name__;break
   if 'error' in data or 'errors' in data:stop='API_error_'+str(data.get('error',{}).get('code','unknown'));break
   if 'warnings' in data:stop='API_warning_stop';break
   batch=data.get('query',{}).get('exturlusage',[])
   if not isinstance(batch,list) or len(batch)>batchlen:stop='unexpected_schema';break
   rows.extend(batch);pages.append(len(batch));respbytes.append(len(b))
   nxt=data.get('continue') or {}
   if not nxt:stop='source_exhausted';break
   if set(nxt)!={'continue','eucontinue'}:stop='unexpected_continuation';break
   mark=hashlib.sha256(json.dumps(nxt,sort_keys=True).encode()).digest()
   if mark in tokens:stop='nonadvancing_cursor';break
   tokens.add(mark);cont=nxt
  results[str(stage)]=stats(rows)
  if stop:break
  if stage==10 and results['10']['distinct_exact_ids_with_page_provenance']==0:stop='no_exact_ID_in_first_ten';break
  if stage==100 and results['100']['distinct_exact_ids_with_page_provenance']<results['10']['distinct_exact_ids_with_page_provenance']+1:stop='no_new_exact_ID_at_100';break
 return dict(wiki=HOST,scope=BASE,at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),stage_attempts=results,success_http_page_sizes=pages,success_http_body_bytes=respbytes,stop_reason=stop or '1000_raw_link_row_cap',last_http_status=status,elapsed_s=round(time.monotonic()-start,2),user_records=0,tiktok_requests=0,media_requests=0,article_texts=0)
if __name__=='__main__':print(json.dumps(run(),indent=2,ensure_ascii=False))
