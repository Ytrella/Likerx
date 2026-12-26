"""Check actual definitions across multidex APKs or pre-package Java classes."""
import argparse, re, struct, zipfile
from pathlib import Path

REQUIRED = {
    'androidx/collection/CircularIntArray',
    'androidx/concurrent/futures/ResolvableFuture',
    'androidx/lifecycle/LifecycleRegistry',
    'androidx/lifecycle/Lifecycle',
    'androidx/arch/core/internal/FastSafeIterableMap',
    'androidx/versionedparcelable/VersionedParcel',
    'androidx/core/R$styleable',
    'androidx/core/R$id',
    'androidx/media3/exoplayer/R$string',
    'androidx/media3/exoplayer/ExoPlayer',
    'com/google/common/util/concurrent/ListenableFuture',
}

def definitions(d):
    def word(i):
        return struct.unpack_from('<I',d,i)[0]
    for i in range(word(96)):
        index=word(word(100)+i*32)
        s=word(word(60)+4*word(word(68)+4*index))
        while d[s]&128:
            s+=1
        yield d[s+2:d.index(b'\0',s)-1].decode('ascii','ignore')

def inspect(path):
    if path.is_dir():
        return {p.relative_to(path).as_posix()[:-6] for p in path.rglob('*.class')}
    with zipfile.ZipFile(path) as z:
        if path.suffix=='.jar':
            return {n[:-6] for n in z.namelist() if n.endswith('.class')}
        return {c for n in z.namelist() if re.fullmatch(r'classes\d*\.dex',n)
                for c in definitions(z.read(n))}

parser=argparse.ArgumentParser()
parser.add_argument('paths',nargs='+',type=Path)
parser.add_argument('--baseline',action='store_true',help='pre-fix APK only, report known gaps')
args=parser.parse_args()
classes=set().union(*(inspect(p) for p in args.paths))
missing=REQUIRED-classes
if missing:
    print('Missing definitions:',', '.join(sorted(missing)))
    if not args.baseline or 'androidx/collection/CircularIntArray' in missing:
        raise SystemExit(1)
else:
    print('PASS Media3 dependency and resource sentinels',len(REQUIRED))
