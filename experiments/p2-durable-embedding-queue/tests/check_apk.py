"""Check compiled AndroidManifest fields against definitions in the actual single classes.dex."""
import pathlib,sys,subprocess,struct,zipfile,re
P=pathlib.Path(__file__).resolve().parents[1]
apk,tools=sys.argv[1:]
manifest=subprocess.check_output([str(pathlib.Path(tools)/'aapt2'),'dump','xmltree',apk,'--file','AndroidManifest.xml'],text=True)
pkg=re.search(r' A: package="([^"]+)"',manifest).group(1)
with zipfile.ZipFile(apk) as z:
 b=z.read('classes.dex');assert z.read('assets/queue.properties')==(P/'assets/queue.properties').read_bytes()
def u(at):return struct.unpack_from('<I',b,at)[0]
def string(i):
 p=u(u(60)+4*i)
 while b[p]&128:p+=1
 p+=1
 return b[p:b.index(0,p)].decode('utf8','replace')
types=[string(u(u(68)+i*4)) for i in range(u(64))]
defs={types[u(u(100)+i*32)] for i in range(u(96))}
for kind in ('activity','service'):
 n=re.search(r'E: '+kind+r' \(line=\d+\)\s+A: [^\n]*?android:name\([^)]*\)="([^"]+)"',manifest).group(1)
 full=pkg+n if n.startswith('.') else n
 assert 'L'+full.replace('.','/')+';' in defs,(kind,full)
assert pkg=='lab.connect.embedqueue' and 'android.intent.category.LAUNCHER' in manifest and 'android.permission.BIND_JOB_SERVICE' in manifest
print('APK: launcher + service resolve to definitions in DEX; exact SQL asset verified')
