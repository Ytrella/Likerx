"""Cross-check aapt2 resolved launcher with class_def_items in ALL packaged DEX files."""
import argparse, re, struct, subprocess, zipfile
def u32(data,offset):return struct.unpack_from('<I',data,offset)[0]
def names(d):
 if len(d)<112 or d[:4]!=b'dex\n':raise ValueError('unsupported dex')
 sn,so=struct.unpack_from('<II',d,56);tn,to=struct.unpack_from('<II',d,64);cn,co=struct.unpack_from('<II',d,96)
 if so+4*sn>len(d) or to+4*tn>len(d) or co+32*cn>len(d):raise ValueError('invalid dex table')
 def name(t):
  s=u32(d,to+4*t)
  if t>=tn or s>=sn:raise ValueError('type index')
  p=u32(d,so+4*s)
  while d[p]&128:p+=1
  p+=1
  return d[p:d.index(b'\0',p)].decode('ascii','replace')
 return {name(u32(d,co+32*i)) for i in range(cn)}
def inspect(aapt,apk):
 badging=subprocess.check_output([aapt,'dump','badging',apk],text=True)
 launch=re.findall(r"^launchable-activity: name='([^']+)'",badging,re.M)
 if len(launch)!=1:raise ValueError('expected one launchable activity')
 fqcn=launch[0];desc='L'+fqcn.replace('.','/')+';'
 with zipfile.ZipFile(apk) as z:
  dex=[n for n in z.namelist() if re.fullmatch(r'classes(?:[2-9][0-9]*)?\.dex',n)]
  classes=set().union(*(names(z.read(n)) for n in dex))
 print('APK',apk.rsplit('/',1)[-1],'; manifest launcher',fqcn,';',len(classes),'DEX definitions;', 'PASS' if desc in classes else 'FAIL (class missing)')
 print('LabActivity definitions:', sorted(x for x in classes if x.endswith('/LabActivity;')))
 return desc in classes
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('aapt2');p.add_argument('apk');args=p.parse_args()
 raise SystemExit(0 if inspect(args.aapt2,args.apk) else 1)
