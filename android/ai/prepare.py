"""Reproducible, offline after filling AI_CACHE. Nothing inside the APK fetches models."""
from pathlib import Path
import sys, subprocess, zipfile, hashlib, shutil
base=Path(__file__).parent
cache=Path(sys.argv[1]).absolute()
out=Path(sys.argv[2]).absolute()
lib=out/'lib/arm64-v8a'
data=out/'assets/ai'
jars=out/'ai-jars'
for d in (cache,lib,data,jars): d.mkdir(parents=True,exist_ok=True)
sums={n:h for h,n in (s.split() for s in (base/'hashes').read_text().splitlines())}
for line in (base/'urls').read_text().splitlines():
    name,url=line.split()
    f=cache/name
    if not f.exists():
        subprocess.run(['curl','-fsSL','--retry','2','--max-time','360','-o',str(f)+'.tmp',url],check=True)
        Path(str(f)+'.tmp').replace(f)
    if hashlib.sha256(f.read_bytes()).hexdigest()!=sums[name]: raise ValueError(name)
    if name.endswith('.aar'):
        with zipfile.ZipFile(f) as z:
            if name not in ('fb.aar','tk.aar'):
                (jars/f.with_suffix('.jar').name).write_bytes(z.read('classes.jar'))
            for path in z.namelist():
                if path.startswith('jni/arm64-v8a/') and path.endswith('.so') and not path.endswith('libfbjni.so'):
                    (lib/Path(path).name).write_bytes(z.read(path))
    elif name=='tk.jar':
        with zipfile.ZipFile(f) as z,zipfile.ZipFile(jars/name,'w') as dst:
            for cls in ('TokenizersLibrary','CharSpan'):
                path='ai/djl/huggingface/tokenizers/jni/'+cls+'.class'
                dst.writestr(path,z.read(path))
    elif name.endswith('.traineddata'):
        (data/'tessdata').mkdir(exist_ok=True)
        shutil.copyfile(f,data/'tessdata'/name)
    elif name=='vosk.zip':
        with zipfile.ZipFile(f) as z:
            for path in z.namelist():
                if path.endswith('/'):continue
                rel=Path(path).relative_to('vosk-model-small-ru-0.22')
                if '..' in rel.parts:raise ValueError()
                target=data/'ru'/rel
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(z.read(path))
    else:shutil.copyfile(f,data/name)
for name in ['NOTICE.txt','urls','hashes','LICENSE.txt']:shutil.copyfile(base/name,data/name)
