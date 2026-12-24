"""Metadata only. Python 3 stdlib. Two requests to fixed, public Wikimedia text resources.
No TikTok requests, no images, audio, video, account/token, JS evaluation, analytics or recursive link following.
Copyright 2026 research author. Permission: use, copy, modify and distribute this source with this notice.
Third-party text and media are not covered by this notice; see REPORT.md.
"""
from html.parser import HTMLParser
import urllib.parse as P, urllib.request as U
import re, json, hashlib, sys
INDEX='https://meta.wikimedia.org/w/index.php?title=Social_media/Credits_and_attribution&oldid=30867562'
CAPTIONS={'en':970122353,'ru':969868175}
classes={'documents':0,'media':0,'TikTok':0}
class NoRedirect(U.HTTPRedirectHandler):
    def redirect_request(self,*args):raise RuntimeError('No redirects are followed.')
def get(url,mime):
    assert P.urlparse(url).hostname in {'meta.wikimedia.org','commons.wikimedia.org'}
    r=U.Request(url,headers={'User-Agent':'LikerxResearch/0.1 (limited public text source audit; no links followed)','Accept':mime})
    with U.build_opener(NoRedirect).open(r,timeout=30) as s:
        assert s.status==200 and s.headers.get_content_type()==mime
        raw=s.read(2_000_001);assert len(raw)<=2_000_000
        classes['documents']+=1;return raw
class Table(HTMLParser):
    def __init__(self):super().__init__();self.rows=[];self.row=None;self.cell=None
    def handle_starttag(self,tag,attrs):
        if tag=='tr':self.row=[];self.cell=None
        if tag in ['th','td'] and self.row is not None:self.cell={'text':'','href':[]};self.row.append(self.cell)
        if tag=='a' and self.cell is not None:self.cell['href'].append(dict(attrs).get('href',''))
    def handle_endtag(self,tag):
        if tag in ['th','td']:self.cell=None
        if tag=='tr' and self.row is not None:self.rows.append(self.row);self.row=None;self.cell=None
    def handle_data(self,text):
        if self.cell is not None:self.cell['text']+=text
def index():
    h=get(INDEX,'text/html').decode();assert 'https://creativecommons.org/licenses/by-sa/4.0/' in h
    t=Table();t.feed(h);rows=[]
    for row in t.rows:
        if len(row)!=4:continue
        urls=[P.urlsplit(x)for x in row[2]['href'] if P.urlsplit(x).hostname in {'tiktok.com','www.tiktok.com','vm.tiktok.com','vt.tiktok.com'}]
        if not urls:continue
        ids=[m.groups()for u in urls if (m:=re.fullmatch(r'/@([^/]+)/video/(\d{15,22})/?',u.path)) and u.scheme=='https']
        rows.append((row[0]['text'].strip(),row[1]['text'].strip(),ids,row[3]['text'].strip()))
    sample=rows[:10]; keys=[s[2][0][1]for s in sample if len(s[2])==1]
    # Hash of control keys, never put an owner's private IDs in an external query.
    return {'revision':30867562,'eligible_table_rows_with_tiktok_link':len(rows),'sample_rule':'first 10 data rows containing a TikTok link, in document order','sample':len(sample),'nonempty_editorial_titles':sum(bool(s[1])for s in sample),'publisher_dates':sum(bool(s[0])for s in sample),'rows_with_one_exact_post_id':len(keys),'distinct_ids':len(set(keys)),'publisher_handles':sorted({h for s in sample for h,_ in s[2]}),'nonempty_credit_cells':sum(bool(s[3])for s in sample),'credited_fair_or_restricted_use':sum(any(k in s[3].lower() for k in ['fair use','restricted use']) for s in sample),'ordered_id_digest':hashlib.sha256('\n'.join(keys).encode()).hexdigest(),'license_text': 'CC BY-SA 4.0, credit Meta-Wiki contributors and link revision','whole_video_rights':'not established'}
def sidecars():
    params={'action':'query','format':'json','formatversion':'2','prop':'revisions','rvslots':'main','rvprop':'ids|content','revids':'|'.join(map(str,CAPTIONS.values()))}
    d=json.loads(get('https://commons.wikimedia.org/w/api.php?'+P.urlencode(params),'application/json'))
    out={}
    for p in d['query']['pages']:
        v=p['revisions'][0];lang=next(k for k,x in CAPTIONS.items() if x==v['revid'])
        assert p['title']=='TimedText:Ikusgela-Euskara batua.webm.'+lang+'.srt'
        s=v['slots']['main']['content']
        timing=re.compile(r'^\s*(\d{2}:\d{2}:\d{2}[.,]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[.,]\d{3})',re.M)
        cues=timing.findall(s);assert cues
        out[lang]={'revision':v['revid'],'timing_lines':len(cues),'positive_intervals':sum(a<b for a,b in cues),'nondecreasing_start':all(cues[i][0]>=cues[i-1][0] for i in range(1,len(cues))),'last_cue_end':cues[-1][1],'utf8_bytes':len(s.encode()),'text_sha256':hashlib.sha256(s.encode()).hexdigest()}
    assert set(out)==set(CAPTIONS)
    return out
if __name__=='__main__':
    result={'publisher_index':index(),'caption_sidecars':sidecars(),'request_count':classes}
    print(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True))
