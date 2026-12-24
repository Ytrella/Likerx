"""One-time preparation of public weights and eight attributed clean read-speech recordings.
Use a scratch directory OUTSIDE this repository. No service credentials, music or TikTok URLs.
"""
from pathlib import Path
import argparse,csv,hashlib,io,json,shutil,subprocess,tarfile,urllib.request,zipfile
REV='70bb2e84b976b7e960aa89f1c648e09c59f894dd'
WF={'vosk-model-small-en-us-0.15.zip':('https://alphacephei.com/vosk/models/', '30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498'),
'vosk-model-small-ru-0.22.zip':('https://alphacephei.com/vosk/models/','961d5ff98a17f4aa6de69864d0aa71fa5bac682301d2b5d17a3f24c5c99a46d4'),
'ggml-tiny-q5_1.bin':('https://huggingface.co/ggerganov/whisper.cpp/resolve/main/','818710568da3ca15689e31a743197b520007872ff9576237bda97bd1b469c3d7')}
def prepare(root,with_sherpa=False):
    root=root.resolve()
    if root==Path(__file__).resolve().parent or Path(__file__).resolve().parent in root.parents:raise ValueError('assets must be outside experiment')
    m=root/'models'; s=root/'samples';m.mkdir(exist_ok=True,parents=True);s.mkdir(exist_ok=True)
    for name,(base,expected) in WF.items():
        p=m/name
        if not p.exists():
            with urllib.request.urlopen(base+name,timeout=60) as f,p.open('wb') as o:shutil.copyfileobj(f,o)
        if hashlib.sha256(p.read_bytes()).hexdigest()!=expected:raise ValueError('weight hash mismatch')
        if name.endswith('.zip'):
            with zipfile.ZipFile(p) as z:
                if any(not (m/i.filename).resolve().is_relative_to(m) for i in z.infolist()):raise ValueError('unexpected member')
                z.extractall(m)
    if with_sherpa:
        g=m/'gigaam'; g.mkdir(exist_ok=True)
        for name,digest in {'model.int8.onnx':'0f61ec8ca69517cb68e24531c5000053b80ab84cf7071cc294571edfae493462','tokens.txt':'c6a37fab667d53c37e66835c90083808daa116c3993c5e93ce518b5a3896de6e'}.items():
            f=g/name
            if not f.exists():
                url='https://huggingface.co/ai-babai/gigaam-v4-onnx/resolve/d39e2a200f596315acef7003d246b65a73e9a327/ctc-e2e/'+name
                with urllib.request.urlopen(url,timeout=80) as src,f.open('wb') as out:shutil.copyfileobj(src,out)
            with f.open('rb') as raw:
                if hashlib.file_digest(raw,'sha256').hexdigest()!=digest:raise ValueError('sherpa weight hash mismatch')
    expected=json.loads((Path(__file__).parent/'results.json').read_text())['clips'];chosen=[]
    for config in ('ru_ru','en_us'):
        base='https://huggingface.co/datasets/google/fleurs/resolve/'+REV+'/data/'+config
        with urllib.request.urlopen(base+'/test.tsv',timeout=60) as f:t=f.read().decode()
        table={r[1]:r for r in csv.reader(io.StringIO(t),delimiter='\t',quoting=csv.QUOTE_NONE)}
        want={c['source_file']:c for c in expected if c['lang']==config[:2]}
        with urllib.request.urlopen(base+'/audio/test.tar.gz',timeout=80) as f,tarfile.open(fileobj=f,mode='r|gz') as ar:
            for i in ar:
                n=Path(i.name).name
                if not i.isfile() or n not in want:continue
                c=want.pop(n); raw=ar.extractfile(i).read()
                if hashlib.sha256(raw).hexdigest()!=c['raw_sha256']:raise ValueError('clip hash mismatch')
                subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-i','pipe:0','-ar','16000','-ac','1','-c:a','pcm_s16le','-y',str(s/c['file'])],input=raw,check=True)
                chosen.append({**c,'reference':table[n][2]})
                if not want:break
        if want:raise ValueError('missing approved test clips')
    (s/'manifest.json').write_text(json.dumps({'revision':REV,'clips':chosen},indent=2,ensure_ascii=False))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--assets',type=Path,required=True);a.add_argument('--sherpa',action='store_true');ns=a.parse_args();prepare(ns.assets,ns.sherpa)
