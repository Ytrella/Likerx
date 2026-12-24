"""A single public CC BY-SA editorial table plus optional independently published control IDs. No private inputs, TikTok, embeds, browser, or media.
Print aggregate counts; --fixture optionally writes reviewed fields to a separate LOCAL-only file.
"""
import argparse, collections, hashlib, json, os, re, time
import urllib.error as E, urllib.parse as P, urllib.request as U
from pathlib import Path
from lxml import html, etree
INDEX='https://pt.wikipedia.org/wiki/'+P.quote('Lista_dos_vídeos_mais_curtidos_no_TikTok')
HOSTS={'pt.wikipedia.org'}
class Restricted(U.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  u=P.urlsplit(newurl)
  if u.scheme!='https' or u.hostname not in HOSTS or u.hostname.split('.')[-2:]!=P.urlsplit(req.full_url).hostname.split('.')[-2:]:
   raise RuntimeError('cross-host redirect prohibited')
  return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(url):
 with U.build_opener(Restricted).open(U.Request(url,headers={'User-Agent':'LikerxResearch/1.0 (two public editorial references; no embeds)'}),timeout=30) as f:
  if f.getcode()!=200 or not f.headers.get_content_type()=='text/html':raise ValueError('expected public text/html')
  b=f.read(2500001)
  if len(b)>2500000:raise ValueError('too large')
 return b
def ids_in(s):
 # Digits MUST be in a canonical video permalink; never follow it.
 pat=r'(?i)(?<![A-Za-z0-9./_-])https?://(?:www\.)?tiktok\.com/@([\w.\-]+)/video/([0-9]{15,22})(?=[/?#\s<"\'&]|$)'
 return [(m.group(2),m.group(1))for m in re.finditer(pat,s)]
def text(el,skipnotes=False):
 if el is None:return ''
 omit=el.xpath('.//sup') if skipnotes else []
 for sub in omit:sub.drop_tree()
 return ' '.join(el.text_content().split())
def parse_index(b):
 doc=html.fromstring(b,parser=html.HTMLParser(encoding='utf-8'))
 rev=re.search(rb'"wgRevisionId"\s*:\s*(\d+)',b)
 canon=doc.xpath('//link[@rel="canonical"]/@href')
 info={'sha256':hashlib.sha256(b).hexdigest(),'size_bytes':len(b),'revision':str(rev.group(1),'ascii') if rev else None}
 if not info['revision']:
  m=re.search(rb'(?:&amp;|&)oldid=(\d{4,})',b)
  if m:info['revision']=str(m.group(1),'ascii')
 license_urls=doc.xpath('//a[contains(@href,"creativecommons.org/licenses/by-sa/4.0")]/@href')
 if not license_urls:raise RuntimeError('license absent; do not process')
 table=doc.xpath('//table[contains(@class,"wikitable")]')[0]; trs=table.xpath('.//tr')
 header=[text(c)for c in trs[0].xpath('./th')]
 assert header[:6]==['Posição','Usuário','Curtidas(milhões)','Descrição da postagem','Música usada','Data do carregamento'],header
 out={}; bad=0; attempted=0; conflicts=set()
 for tr in trs[1:]:
  tds=tr.xpath('./td|./th')
  if len(tds)<6:continue
  attempted+=1
  c=tds[3]; refs=c.xpath('.//sup//a/@href')
  keys={}
  for ref in refs:
   anchor=P.urlsplit(ref).fragment
   if not anchor.startswith('cite_note'):continue
   nodes=doc.xpath('//*[@id=$a]',a=anchor)
   for node in nodes:
    for url in node.xpath('.//a/@href'):
     for i,handle in ids_in(url):keys[i]=handle
  if len(keys)!=1:bad+=1;continue
  i,handle=next(iter(keys.items()))
  name,desc,posted=text(tds[1],True),text(tds[3],True),text(tds[5],True)
  if not desc or not name or not re.search(r'\d{4}',posted):bad+=1;continue
  if i in out:conflicts.add(i);continue
  out[i]=dict(id=i,author=name,editorial_context=desc,published_at_source_text=posted,canonical_url='https://www.tiktok.com/@'+handle+'/video/'+i)
 for i in conflicts:del out[i]
 info.update(table_rows=attempted,rejected_missing_or_nonunique=bad,conflicting_ids_excluded=len(conflicts),distinct_eligible_rows=len(out))
 return out,info
def evaluate(ids,index):
 matches=[index[i] for i in ids if i in index]
 return {'requested_known_public_ids':len(ids),'matched':len(matches),'not_in_this_index':len(ids)-len(matches),'field_counts':{key:sum(bool(row.get(key))for row in matches)for key in ['author','editorial_context','published_at_source_text','canonical_url','creator_caption','hashtags','preview_ref','duration','subtitles','media_ref']}}
def main(fixture, external):
 b=fetch(INDEX);index,info=parse_index(b)
 keys=list(index)[:10]; assert len(keys)==10
 result={'index':info,'source_positive_control':evaluate(keys,index),'platform_requests':0,'media_requests':0,'user_records_read':0}
 if external:
  ids=Path(external).read_text().splitlines()
  assert len(ids)==len(set(ids))==10 and all(re.fullmatch(r'[0-9]{15,22}',v)for v in ids)
  result['external_public_control']=evaluate(ids,index)
 if fixture:
  dst=Path(fixture);dst.mkdir(mode=0o700,parents=True,exist_ok=True)
  def export(name,rows):
   with os.fdopen(os.open(dst/name,os.O_WRONLY|os.O_TRUNC|os.O_CREAT,0o600),'w') as f:
    for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
  export('source.jsonl',[{k:v for k,v in row.items()if k in {'id','author','editorial_context','canonical_url'}} for row in index.values()])
  export('source-positive.jsonl',[{'id':i}for i in keys])
  if external:export('external-public.jsonl',[{'id':i}for i in ids])
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--fixture-dir',help='optional directory outside publication tree; public fixture only')
 p.add_argument('--external-public-10',help='optional exactly ten ALREADY PUBLISHED, non-user, post IDs, one per line; never sent to internet')
 o=p.parse_args()
 print(json.dumps(main(o.fixture_dir,o.external_public_10),ensure_ascii=False,sort_keys=True,indent=2))
