"""Small read-only Linux preflight. No AVD/model download, APK install or emulator launch."""
from pathlib import Path
from datetime import datetime,timezone
import json,os,platform,shutil,urllib.request,xml.etree.ElementTree as ET
roots={p for p in (os.environ.get('ANDROID_HOME'),os.environ.get('ANDROID_SDK_ROOT'),str(Path.home()/'Android/Sdk'),'/opt/android-sdk','/usr/lib/android-sdk','/tmp/likerx-api36-kit') if p}
candidates=['emulator','adb','sdkmanager','avdmanager','qemu-system-aarch64','qemu-aarch64','launch_cvd']
flags=Path('/proc/cpuinfo').read_text().split() if Path('/proc/cpuinfo').is_file() else []
r={'utc':datetime.now(timezone.utc).isoformat(),'architecture':platform.machine(),'os':platform.system(),'host_page_bytes':os.sysconf('SC_PAGE_SIZE'),'kvm_exists':Path('/dev/kvm').exists(),'kvm_read_write':os.access('/dev/kvm',os.R_OK|os.W_OK),'vmx_or_svm_visible':bool(set(flags)&{'vmx','svm'}),'tools_on_path':{k:bool(shutil.which(k)) for k in candidates},'emulator_in_standard_sdk_roots':any((Path(x)/'emulator/emulator').is_file() for x in roots),'adb_in_standard_sdk_roots':any((Path(x)/'platform-tools/adb').is_file() for x in roots),'system_images_in_standard_sdk_roots':sum(len(list((Path(x)/'system-images').glob('android-*/*/*/system.img'))) for x in roots),'avd_descriptors_in_default_avd_home':len(list(Path(os.environ.get('ANDROID_AVD_HOME') or Path.home()/'.android/avd').glob('*.ini'))),'workspace_free_GiB':round(shutil.disk_usage('.').free/2**30,2),'tmp_free_GiB':round(shutil.disk_usage('/tmp').free/2**30,2)}
# Fetch only the small package catalog, never the actual package.
url='https://dl.google.com/android/repository/sys-img/google_apis/sys-img2-4.xml'
try:
 data=urllib.request.urlopen(url,timeout=12).read(3_000_001);assert len(data)<=3_000_000
 xml=ET.fromstring(data);pkg=next(x for x in xml.iter('remotePackage') if x.get('path')=='system-images;android-35;google_apis_ps16k;arm64-v8a')
 r['google_catalog']={'url':url,'package':pkg.get('path'),'revision':int(pkg.findtext('revision/major')),'zip_bytes':int(pkg.findtext('archives/archive/complete/size')),'archive':pkg.findtext('archives/archive/complete/url')}
except Exception as err:r['google_catalog']={'status':'unavailable','reason':type(err).__name__}
print(json.dumps(r,ensure_ascii=False,indent=2))
