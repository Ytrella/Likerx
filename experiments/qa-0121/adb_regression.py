"""Read-only evidence plus isolated QA install and UI pilot. NEVER run on Founder phone.
This is a stage-gated candidate harness: API 30 results do not prove API 31+ or ARM64.
No automatic app-data clear or uninstall; fail closed on missing controls.
"""
import argparse,hashlib,json,pathlib,re,subprocess,time,xml.etree.ElementTree as ET
class QA:
 def __init__(self,a):
  self.a=a;self.out=pathlib.Path(a.out);self.out.mkdir(parents=True,exist_ok=True)
  self.results=[];self.log=None
 def adb(self,*args,timeout=40,check=True,binary=False):
  p=subprocess.run([self.a.adb,'-s',self.a.serial,*args],capture_output=True,timeout=timeout)
  if check and p.returncode:raise RuntimeError('adb '+str(args[:2])+': '+p.stderr.decode(errors='replace')[-1000:])
  return p.stdout if binary else p.stdout.decode(errors='replace').strip()
 def save(self,name,body):
  (self.out/name).write_bytes(body if isinstance(body,bytes) else body.encode())
 def record(self,name,status,detail):
  self.results.append(dict(case=name,status=status,detail=detail))
  self.save('results.json',json.dumps(self.results,indent=2,ensure_ascii=False))
  print(name,status,detail,flush=True)
 def snapshot(self,name):
  self.save(name+'.png',self.adb('exec-out','screencap','-p',binary=True))
  self.adb('shell','uiautomator','dump','/sdcard/likerx-qa-window.xml',timeout=90)
  x=self.adb('shell','cat','/sdcard/likerx-qa-window.xml')
  self.save(name+'.xml',x)
  return ET.fromstring(x)
 def find(self,pattern,seconds=75):
  end=time.monotonic()+seconds
  while time.monotonic()<end:
   try:
    root=self.snapshot('latest')
    for n in root.iter('node'):
     if any(re.search(pattern,n.get(k,''),re.I) for k in ('text','content-desc')):
      coords=list(map(int,re.findall(r'\d+',n.get('bounds',''))))
      if len(coords)==4:
       x1,y1,x2,y2=coords;return ((x1+x2)//2,(y1+y2)//2,n.get('text',''))
   except (RuntimeError,ET.ParseError,subprocess.TimeoutExpired):pass
   time.sleep(2)
  raise RuntimeError('Control not observed: '+pattern)
 def tap(self,pattern,seconds=75):
  x,y,_=self.find(pattern,seconds)
  self.adb('shell','input','tap',str(x),str(y));time.sleep(2)
 def ensure_safe(self):
  if not re.fullmatch(r'emulator-\d+',self.a.serial):raise RuntimeError('Only isolated emulator serial allowed')
  if self.adb('shell','getprop','ro.kernel.qemu')!='1':raise RuntimeError('Not an emulator')
  if self.adb('shell','getprop','sys.boot_completed')!='1':raise RuntimeError('Android not fully booted')
  if self.adb('shell','getenforce')!='Enforcing':raise RuntimeError('SELinux not enforcing')
  if 'found' not in self.adb('shell','service','check','package'):raise RuntimeError('PackageManager unavailable')
  self.adb('shell','cmd','connectivity','airplane-mode','enable')
  self.adb('shell','svc','wifi','disable')
  if self.adb('shell','settings','get','global','airplane_mode_on')!='1' or self.adb('shell','settings','get','global','wifi_on')!='0':raise RuntimeError('Offline not verified')
  conn=self.adb('shell','dumpsys','connectivity')
  if 'Active default network: none' not in conn:raise RuntimeError('Could not establish no active default network')
  props={k:self.adb('shell','getprop',k) for k in ('ro.build.version.sdk','ro.product.cpu.abilist','ro.build.version.security_patch')}
  self.save('device.json',json.dumps(props,indent=2))
 def collect_crash(self):
  self.save('crash-buffer.txt',self.adb('logcat','-d','-b','crash','-v','threadtime',timeout=60,check=False))
  self.save('activity.txt',self.adb('shell','dumpsys','activity','activities',check=False))
  self.save('process.txt',self.adb('shell','pidof',self.a.package,check=False))
 def init(self):
  self.ensure_safe()
  # Full buffer remains private. Do not truncate or clear device logs.
  self.log=subprocess.Popen([self.a.adb,'-s',self.a.serial,'logcat','-v','threadtime','-T','1'],stdout=open(self.out/'logcat-private.txt','wb'),stderr=subprocess.STDOUT)
  apk=pathlib.Path(self.a.apk)
  sha=hashlib.sha256(apk.read_bytes()).hexdigest()
  if sha!=self.a.sha256:raise RuntimeError('APK checksum mismatch')
  if not self.a.reuse and self.adb('shell','pm','path',self.a.package,check=False):raise RuntimeError('Existing app; refuse to overwrite; use --reuse only on dedicated test emulator')
  result=self.adb('install','-r',str(apk),timeout=self.a.install_timeout,check=False)
  self.save('install.txt',result)
  if 'Success' not in result:raise RuntimeError('Install not confirmed: '+result)
  self.record('install','PASS',sha)
  self.adb('shell','am','start','-W','-n',self.a.package+'/app.likerx.local.LibraryActivity',timeout=120)
  self.find('Восстановить JSON|Публикаций|Библиотека',120)
  if not self.adb('shell','pidof',self.a.package,check=False) or self.a.package not in self.adb('shell','dumpsys','activity','activities'):raise RuntimeError('Target process/activity not observed')
  self.record('launch','PASS','Observed accessible app UI; not playback')
 def run(self):
  self.init()
  self.adb('push',str(pathlib.Path(self.a.fixtures)/'Likerx-QA.json'),'/sdcard/Download/Likerx-QA.json',timeout=120)
  self.adb('push',str(pathlib.Path(self.a.fixtures)/'7000000000000000123.mp4'),'/sdcard/Download/7000000000000000123.mp4',timeout=120)
  self.tap('^Восстановить JSON$')
  # Different local providers may present different picker navigation. If not seen,
  # stop at observed UI rather than coordinate-guessing across system dialogs.
  self.tap('Копия Likerx|Выбрать файл|Choose file')
  self.tap('Likerx-QA.json')
  self.tap('Добавить в библиотеку|Объединить с библиотекой')
  self.find('Публикаций.*2|QA PERFUME 001|QA LOCKED 002')
  self.record('restore-smoke','PASS','Observed fixture UI; verify exact count/profile separately')
  self.tap('QA PERFUME 001')
  self.tap('^Выбрать MP4$')
  self.tap('7000000000000000123.mp4')
  # Picker attaches AND attempts playback immediately in 0.12.1. Preserve crash logs.
  time.sleep(15);self.snapshot('after-picker');self.collect_crash()
  if not self.adb('shell','pidof',self.a.package,check=False):
   self.record('attach-play','FAIL','App process missing after file picker');return
  # If playback dialog is open, close to trigger the explicit Смотреть path.
  try:self.tap('^Закрыть$',30)
  except RuntimeError:pass
  self.tap('^Смотреть$')
  time.sleep(20);self.snapshot('after-watch');self.collect_crash()
  if not self.adb('shell','pidof',self.a.package,check=False):
   self.record('watch','FAIL','App process missing after Смотреть');return
  self.record('watch','UNVERIFIED','Process alive; require first-frame diagnostic and actual motion/audio')
  self.tap('^Закрыть$')
  self.tap('Дополнительно')
  self.tap('Диагностика просмотра')
  try:
   self.find('first frame',35);self.record('media3-first-frame','PASS','Observed diagnostic first frame; sound/replay not established')
  except RuntimeError:self.record('media3-first-frame','UNVERIFIED','No first-frame evidence')
  # Further controls vary across versions. Capture evidence and stop.
  self.record('watch-replay-sound','UNVERIFIED','Need motion/replay/audio evidence; diagnostic first frame does not prove sound')
 def verify_open_screen(self):
  # Separate operator checkpoints let independent cases run even if player crashed.
  # Each verification requires already visible evidence in the dedicated emulator.
  self.ensure_safe()
  case=self.a.open_screen
  if case=='analysis':
   xml=self.snapshot('analysis-result')
   strings=' '.join(n.get('text','')+' '+n.get('content-desc','') for n in xml.iter('node'))
   self.record('ocr','PASS' if re.search(r'МУЖСКИЕ\s+ДУХИ|WINTER\s+PERFUME',strings,re.I) and 'OCR' in strings else 'UNVERIFIED','Check fixture text on Results screen')
   self.record('category','PASS' if re.search(r'Парфюмерия\s*·\s*автоматически',strings,re.I) else 'UNVERIFIED','Require automatic perfume category')
   self.record('index','PASS' if 'В индексе' in strings else 'UNVERIFIED','Vector presence is not semantic retrieval quality')
   self.record('asr-tone-negative','UNVERIFIED','Tone fixture has no speech; use separately authorised speech sample for positive recognition')
  elif case=='search':
   # Query should be manually entered via available UI; not typing Cyrillic with adb.
   xml=self.snapshot('search-result')
   strings=' '.join(n.get('text','')+' '+n.get('content-desc','') for n in xml.iter('node'))
   ok=bool(self.a.query and self.a.query in strings and re.search(r'QA PERFUME 001\s*·\s*по смыслу',strings,re.I))
   self.record('semantic-search','PASS' if ok else 'UNVERIFIED','Precondition: query with no exact terms from fixture, screenshot includes query and semantic result')
  elif case=='backup':
   # Verify exact exported bytes after user-visible export, not private DB.
   dest=pathlib.Path(self.a.backup_file)
   data=json.loads(dest.read_text(encoding='utf-8'))
   rows={r['id']:r for r in data['rows']}
   expected={'7000000000000000123','7000000000000000124'}
   assert set(rows)==expected and data['count']==2
   assert rows['7000000000000000124']['locked'] is True and rows['7000000000000000124']['folder']==4
   assert all(r['sources'].get('favorite')=='2025-01-02' for r in rows.values())
   assert any(set(x['sources'])==expected for x in data['profile']['lists'])
   self.record('backup-bytes','PASS','Expected IDs, flags, locked category and collection preserved; separate restore required')

 def close(self):
  try:self.collect_crash()
  except Exception:pass
  if self.log:self.log.terminate();self.log.wait(timeout=10)
def cli():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--adb',default='adb');p.add_argument('--serial',required=True);p.add_argument('--apk',required=True);p.add_argument('--sha256',required=True);p.add_argument('--package',default='app.likerx.review');p.add_argument('--fixtures',required=True);p.add_argument('--out',required=True);p.add_argument('--reuse',action='store_true');p.add_argument('--install-timeout',type=int,default=720);p.add_argument('--launch-only',action='store_true');p.add_argument('--open-screen',choices=['analysis','search','backup']);p.add_argument('--backup-file');p.add_argument('--query');a=p.parse_args()
 q=QA(a)
 try:
  if a.open_screen:q.verify_open_screen()
  elif a.launch_only:q.init()
  else:q.run()
 except (RuntimeError,subprocess.TimeoutExpired,ET.ParseError,AssertionError,ValueError,OSError) as e:
  q.record('stage','BLOCKED',str(e));raise SystemExit(2)
 finally:q.close()
if __name__=='__main__':cli()
