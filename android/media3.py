"""Resolve a pinned Media3 runtime into a clean, per-run directory.
Usage: python3 android/media3.py CACHE OUTPUT. No APK, no signer.
"""
import hashlib, os, shutil, subprocess, sys, tempfile, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

def artifact(entry):
    digest, spec = entry.split()
    name = Path(spec).name
    path = cache / name
    # Previous releases used .jar.jar for Maven jar artifacts.
    if not path.exists() and name.endswith('.jar') and (cache/(name+'.jar')).exists():
        path = cache/(name+'.jar')
    if not path.exists():
        base = ('https://dl.google.com/dl/android/maven2/' if spec.startswith('androidx/')
                else 'https://repo.maven.apache.org/maven2/')
        with tempfile.NamedTemporaryFile(dir=cache) as f:
            subprocess.run(['curl','-fsSL','--max-time','90','--retry','2',base+spec,'-o',f.name],check=True)
            if hashlib.sha256(Path(f.name).read_bytes()).hexdigest()!=digest:
                raise ValueError(name)
            shutil.copyfile(f.name,path)
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError('Dependency checksum mismatch: '+name)
    if name.endswith('.jar'):
        (jars/name).write_bytes(raw)
        return
    with zipfile.ZipFile(path) as aar:
        package=ET.fromstring(aar.read('AndroidManifest.xml')).attrib['package']
        (jars/(path.stem+'.jar')).write_bytes(aar.read('classes.jar'))
        res=out/package/'res'
        for part in aar.namelist():
            if part.startswith('res/') and not part.endswith('/'):
                aar.extract(part,out/package)
        if res.exists():
            subprocess.run([os.environ['BUILD_TOOLS']+'/aapt2','compile','--dir',str(res),
                            '-o',str(out/(package+'.zip'))],check=True)
            return package

if __name__=='__main__':
    cache,out=map(Path,sys.argv[1:])
    cache.mkdir(exist_ok=True,parents=True)
    jars=out/'jars'
    jars.mkdir(parents=True)
    entries=Path(__file__).with_suffix('.lock').read_text().splitlines()
    with ThreadPoolExecutor(4) as pool:
        packages=sorted(filter(None,pool.map(artifact,entries)))
    assert {'androidx.core','androidx.media3.exoplayer'} <= set(packages)
    (out/'packages').write_text(':'.join(packages))
    print('Verified',len(entries),'artifacts, compiled resources:',packages)
