"""Generate private, isolated QA-only source data and original color/text/tone MP4.
No external video, account, music, or network. A positive Russian ASR test needs
a separately supplied approved speech sample (do not count the tone as speech)."""
import argparse,json,pathlib,subprocess
p=argparse.ArgumentParser();p.add_argument('out');p.add_argument('--font',default='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf');a=p.parse_args()
out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True)
ids=['7000000000000000123','7000000000000000124']
rows=[]
for i,x in enumerate(ids):
 rows.append(dict(id=x,url='https://www.tiktok.com/share/video/'+x+'/',title='QA PERFUME 001' if i==0 else 'QA LOCKED 002',folder=-1 if i==0 else 4,locked=i==1,checked=False,added=100-i,date='2025-01-01',sources={'like':'2025-01-01','favorite':'2025-01-02'},caption='' if i==0 else 'winter fragrance wood perfume'))
backup={'format':'likerx:2','count':len(rows),'rows':rows,'profile':{'stars':[],'follows':[],'done':[],'topic':-1,'lists':[{'name':'QA Collection','ids':[],'sources':ids}]}}
(out/'Likerx-QA.json').write_text(json.dumps(backup,ensure_ascii=False),encoding='utf8')
video=out/(ids[0]+'.mp4')
vf="drawbox=x=0:y=72:w=iw:h=118:color=black:t=fill,drawtext=fontfile="+a.font+":text='МУЖСКИЕ ДУХИ':fontcolor=white:fontsize=32:x=(w-tw)/2:y=92,drawtext=fontfile="+a.font+":text='WINTER PERFUME':fontcolor=white:fontsize=27:x=(w-tw)/2:y=133"
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','lavfi','-i','testsrc2=size=480x270:rate=15','-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-vf',vf,'-t','8','-c:v','libx264','-pix_fmt','yuv420p','-preset','veryfast','-c:a','aac','-movflags','+faststart',str(video)],check=True)
subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_name,codec_type,width,height:format=duration','-of','json',str(video)],check=True)
print('QA fixture ready, not real TikTok material')
