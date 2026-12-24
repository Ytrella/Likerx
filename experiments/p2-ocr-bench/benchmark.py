"""Offline OCR benchmark on synthetic text cards, no media/user data/network."""
import os, json, statistics, subprocess, tempfile, time, resource, random, hashlib
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'tessdata'
FONT=Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
EXPECTED={
 'eng':'7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2',
 'rus':'e16e5e036cce1d9ec2b00063cf8b54472625b9e14d893a169e2b0dedeb4df225'}
TEXTS=[('ru','Тренировка мышц плеча'),('ru','Книги о привычках'),('ru','Уход за кожей лица'),
       ('en','Strength training routine'),('en','Books about habits'),('en','Skincare ingredients'),
       ('mix','Бизнес: marketing strategy'),('mix','Новый laptop review')]
CASES={'clean':(52,0,False),'small':(20,0,False),'low_contrast':(32,0.8,True)}
def norm(s):return ' '.join(s.casefold().split())
def distance(a,b):
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        nextrow=[i]
        for j,y in enumerate(b,1):nextrow.append(min(nextrow[-1]+1,row[j]+1,row[j-1]+(x!=y)))
        row=nextrow
    return row[-1]
def fixture(text,style,path):
    fs,blur,noise=CASES[style]; rng=random.Random(437)
    bg=200 if noise else 255;fg=145 if noise else 0
    im=Image.new('L',(960,160),bg); d=ImageDraw.Draw(im); f=ImageFont.truetype(str(FONT),fs)
    d.text((25,35),text,fill=fg,font=f)
    if noise: im=Image.frombytes('L',im.size,bytes(min(255,max(0,v+rng.randint(-12,12))) for v in im.tobytes()))
    if blur:im=im.filter(ImageFilter.GaussianBlur(blur))
    im.save(path)
def run_ocr(path,langs,psm):
    # wait4 records this child process peak RSS on Linux, output not interpreted until exit.
    with tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as err:
        start=time.perf_counter()
        p=subprocess.Popen(['tesseract',str(path),'stdout','--tessdata-dir',str(DATA),'-l',langs,'--oem','1','--psm',str(psm)],stdout=out,stderr=err,env={**os.environ,'OMP_THREAD_LIMIT':'1'})
        _,status,usage=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(status)
        elapsed=time.perf_counter()-start;out.seek(0)
        if p.returncode!=0: raise RuntimeError(f'tesseract exit {p.returncode}')
        return out.read().decode('utf8').strip(),elapsed,usage.ru_maxrss/1024
def stats(rows):
    times=sorted(r['seconds'] for r in rows); n=len(times)
    return dict(n=n,cer=sum(r['errors'] for r in rows)/max(1,sum(r['characters'] for r in rows)),exact=sum(r['errors']==0 for r in rows),mean_ms=round(1000*statistics.mean(times),2),p50_ms=round(1000*statistics.median(times),2),p95_ms=round(1000*times[max(0,__import__('math').ceil(.95*n)-1)],2),peak_child_rss_mib=round(max(r['rss_mib'] for r in rows),2))
def main():
    for lang,expected in EXPECTED.items():
        assert hashlib.sha256((DATA/(lang+'.traineddata')).read_bytes()).hexdigest()==expected
    results={}
    with tempfile.TemporaryDirectory() as tmp:
        imgs=[]
        for i,(lang,truth) in enumerate(TEXTS):
            for style in CASES:
                p=Path(tmp)/f'{i}-{style}.png';fixture(truth,style,p);imgs.append((lang,truth,style,p))
        blanks=[]
        for color in (255,200,0):
            blank=Path(tmp)/f'blank-{color}.png'; Image.new('L',(960,160),color).save(blank);blanks.append(blank)
        for langs,psm in (('eng',7),('rus+eng',7),('rus+eng',6)):
            rows=[]
            for lang,truth,style,p in imgs:
                text,elapsed,rss=run_ocr(p,langs,psm); a,b=norm(truth),norm(text)
                rows.append(dict(language=lang,style=style,errors=distance(a,b),characters=len(a),seconds=elapsed,rss_mib=rss))
            false_blank=sum(bool(norm(run_ocr(p,langs,psm)[0])) for p in blanks)
            results[f'{langs}:psm{psm}']=dict(all=stats(rows),by_language={l:stats([r for r in rows if r['language']==l]) for l in ('ru','en','mix')},by_style={s:stats([r for r in rows if r['style']==s]) for s in CASES},blank_nonempty_count=false_blank,blank_total=len(blanks),model_bytes=sum((DATA/(l+'.traineddata')).stat().st_size for l in langs.split('+')),rows=rows)
    print(json.dumps(results,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
