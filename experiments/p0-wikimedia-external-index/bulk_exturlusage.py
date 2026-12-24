"""Independent larger-batch confirmation after successful 10+100 pilot; same wiki, scope, link rules.
Up to four serial requests of 500 (documented max), no retries, discard any rows beyond first 1000 immediately after counting.
"""
import datetime, hashlib, json, time
import urllib.error as E, urllib.parse as P, urllib.request as U
from probe_exturlusage import BASE,HOST,PATH,USER_AGENT,NoRedirects,stats
def run():
 client=U.build_opener(NoRedirects); cont={}; seen=set(); sizes=[];rows=[]; status=None;stop='four_page_budget';start=time.monotonic();sizes_bytes=[]
 for ix in range(4):
  if ix:time.sleep(3)
  url='https://'+HOST+PATH+'?'+P.urlencode(dict(BASE,eulimit=500,**cont))
  try:
   with client.open(U.Request(url,headers={'User-Agent':USER_AGENT,'Accept':'application/json'}),timeout=25)as r:
    status=r.status
    if r.headers.get_content_type()!='application/json':stop='non_json_stop';break
    b=r.read(1500001)
    if len(b)>1500000:stop='body_too_large';break
   d=json.loads(b)
  except E.HTTPError as e:status=e.code;stop='http_'+str(e.code);break
  except Exception as e:stop='transport_'+type(e).__name__;break
  if 'errors'in d or 'error'in d or 'warnings'in d:stop='api_error_or_warning_stop';break
  batch=d.get('query',{}).get('exturlusage',[])
  if not isinstance(batch,list) or len(batch)>500:stop='invalid_batch';break
  sizes.append(len(batch));sizes_bytes.append(len(b));rows.extend(batch[:1000-len(rows)])
  if len(rows)==1000:stop='1000_analyzed';break
  nxt=d.get('continue') or {}
  if not nxt:stop='source_exhausted';break
  if set(nxt)!={'continue','eucontinue'}:stop='invalid_continuation';break
  mark=hashlib.sha256(json.dumps(nxt,sort_keys=True).encode()).digest()
  if mark in seen:stop='repeating_cursor';break
  seen.add(mark);cont=nxt
 return dict(wiki=HOST,scope=BASE,mode='independent larger batch; not additive with pilot',at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),last_http_status=status,stop_reason=stop,api_page_row_counts=sizes,api_page_body_bytes=sizes_bytes,raw_rows_delivered=sum(sizes),tail_rows_not_analyzed=sum(sizes)-len(rows),analysis=stats(rows),prefixes_for_rerun_comparison={str(n):stats(rows[:n]) for n in (10,100,442) if len(rows)>=n},elapsed_s=round(time.monotonic()-start,2),media_requests=0,tiktok_requests=0,personal_data_inputs=0,article_body_requests=0,public_titles_or_IDs_persisted=0)
if __name__=='__main__':print(json.dumps(run(),indent=2,ensure_ascii=False))
