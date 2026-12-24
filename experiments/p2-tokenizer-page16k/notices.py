"""Emit lock-derived Rust dependency attribution bundle (metadata-filtered graph, incl build deps)."""
import argparse,json,shutil,subprocess,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args(); out=a.out.resolve();out.mkdir(exist_ok=True,parents=True)
data=json.loads(subprocess.check_output(['cargo','metadata','--locked','--offline','--format-version','1','--filter-platform','aarch64-linux-android'],cwd=Path(__file__).resolve().parent/'native'))
rows=[]
for k in sorted(data['packages'],key=lambda p:(p['name'],p['version'])):
 if not k.get('source'):continue
 d=Path(k['manifest_path']).parent;dest=out/(k['name']+'-'+k['version']);dest.mkdir(exist_ok=True)
 names=set()
 for pat in ['LICENSE*','LICENCE*','COPYING*','NOTICE*','UNLICENSE*','COPYRIGHT*']:
  names.update(x.name for x in d.glob(pat) if x.is_file() and x.stat().st_size<524288)
 if k.get('license_file') and (d/k['license_file']).is_file(): names.add(k['license_file'])
 for name in names:shutil.copyfile(d/name,dest/Path(name).name)
 # This macro subcrate omits repository-root licenses from the crate tarball.
 # Same bytes verified against upstream repository at source revision in .cargo_vcs_info.
 if not names and k['name']=='jni-sys-macros' and k['version']=='0.4.1':
  peer=d.parent/'jni-sys-0.4.1'
  for fn,sha in {'LICENSE-APACHE':'c6596eb7be8581c18be736c846fb9173b69eccf6ef94c5135893ec56bd92ba08','LICENSE-MIT':'1d85bd754b04ceec93e98e890edd1fa3c6a22e81bcb32135806beeccefa51cd1'}.items():
   b=(peer/fn).read_bytes();assert hashlib.sha256(b).hexdigest()==sha
   (dest/fn).write_bytes(b);names.add(fn)
 rows.append({'crate':k['name'],'version':k['version'],'license':k.get('license'),'repository':k.get('repository'),'files':sorted(names)})
(out/'SBOM.json').write_text(json.dumps(rows,indent=1)+'\n')
print(len(rows),'resolved crates including build dependencies; no bundled license text for',sum(not r['files'] for r in rows))
