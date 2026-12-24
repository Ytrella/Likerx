"""Prepare only approved pinned public speech/ambient inputs in a scratch directory."""
import csv,hashlib,io,json,subprocess,tarfile,urllib.request as u,concurrent.futures,argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
FLEURS='70bb2e84b976b7e960aa89f1c648e09c59f894dd'
ESC='33c8ce9eb2cf0b1c2f8bcf322eb349b6be34dbb6'
# All earlier FLEURS prompt IDs excluded, including other speakers reading that prompt.
OLD={'1819','1781','1926','1917','1904','1675','1950','1728'}
NAMES=['1-17367-A-10.wav','1-21189-A-10.wav','1-26222-A-10.wav','1-28135-A-11.wav','1-39901-A-11.wav','1-61252-A-11.wav','1-17150-A-12.wav','1-17565-A-12.wav','1-17742-A-12.wav','1-21934-A-38.wav','1-21935-A-38.wav','1-35687-A-38.wav']
def convert(raw,p):
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-i','pipe:0','-ar','16000','-ac','1','-c:a','pcm_s16le','-y',str(p)],input=raw,check=True)
def main(root,with_models=False):
    if root.resolve().is_relative_to(HERE):raise ValueError('assets must stay outside experiment')
    out=root/'data';out.mkdir(exist_ok=True,parents=True)
    pins=json.loads((HERE/'sources.json').read_text())
    if with_models:
        import shutil
        mm=root/'models';mm.mkdir(exist_ok=True)
        for name,desc in pins['models'].items():
            if name not in ('vad.onnx','giga.onnx','whisper.bin','tokens.txt'):raise ValueError('unexpected model')
            dest=mm/name
            if not dest.exists():
                with u.urlopen(desc['url'],timeout=90) as src,dest.open('wb') as out_model:shutil.copyfileobj(src,out_model)
            with dest.open('rb') as f:
                if hashlib.file_digest(f,'sha256').hexdigest()!=desc['sha256']:raise ValueError('mismatched weight')

    def speech(config):
        base=f'https://huggingface.co/datasets/google/fleurs/resolve/{FLEURS}/data/{config}'
        t=u.urlopen(base+'/test.tsv',timeout=60).read().decode()
        rows={r[1]:r for r in csv.reader(io.StringIO(t),delimiter='\t',quoting=csv.QUOTE_NONE)}
        sel=[];seen=set(OLD)
        with u.urlopen(base+'/audio/test.tar.gz',timeout=90) as f,tarfile.open(fileobj=f,mode='r|gz') as a:
            for item in a:
                n=Path(item.name).name
                if not item.isfile() or n not in rows or rows[n][0] in seen:continue
                seen.add(rows[n][0]);b=a.extractfile(item).read();fn=f'{config}-{len(sel)}.wav';convert(b,out/fn)
                sel.append(dict(lang=config[:2],file=fn,source=n,id=rows[n][0],reference=rows[n][2],sha256=hashlib.sha256(b).hexdigest()))
                if len(sel)==6:break
        assert len(sel)==6;return sel
    def amb(n):
        base=f'https://raw.githubusercontent.com/karolpiczak/ESC-50/{ESC}'
        b=u.urlopen(base+'/audio/'+n,timeout=50).read();convert(b,out/n)
        return dict(file=n,sha256=hashlib.sha256(b).hexdigest())
    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        sr=[ex.submit(speech,c) for c in ('ru_ru','en_us')]
        noise=list(ex.map(amb,NAMES));data=sum((f.result() for f in sr),[])
    d={'fleurs_revision':FLEURS,'esc_revision':ESC,'speech':data,'ambient':noise}
    for actual,key in ((data,'speech'),(noise,'ambient')):
        expected={v['file']:v['sha256'] for v in pins[key]}
        if {v['file']:v['sha256'] for v in actual}!=expected:raise ValueError('source/sample mismatch')
    (root/'manifest.json').write_text(json.dumps(d,indent=2,ensure_ascii=False))
    print('acquired',len(data),'distinct speech recordings;',len(noise),'ambient')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--assets',type=Path,required=True);a.add_argument('--with-models',action='store_true');ns=a.parse_args();main(ns.assets,ns.with_models)
