import pathlib,unittest,xml.etree.ElementTree as ET
D=pathlib.Path(__file__).resolve().parents[1]
M=(D/'AndroidManifest.xml').read_text() if (D/'AndroidManifest.xml').exists() else '<manifest/>'
f=D/'src/lab/connect/mediaprobe/MainActivity.java'; C=f.read_text() if f.exists() else ''
class Audit(unittest.TestCase):
 def test_no_permissions_or_backup(self):
  x=ET.fromstring(M);self.assertEqual(x.findall('uses-permission'),[]); self.assertIn('android:allowBackup="false"',M);self.assertIn('android:usesCleartextTraffic="false"',M)
 def test_share_filters(self):
  for v in ['android.intent.action.SEND','android.intent.action.SEND_MULTIPLE','text/plain','video/*']: self.assertIn(v,M)
 def test_no_raw_or_network(self):
  self.assertIn('class MainActivity',C)
  for v in ['Log.', 'EXTRA_TEXT','getStringExtra(','getText()', 'getPath()', 'getDisplayName','getSharedPreferences(', 'getInputStream(', 'getOutputStream(', 'loadUrl(', 'new URL(', 'new File(', 'startService(', 'startActivity(', 'MediaStore.', 'WebView', 'getMessage()', 'printStackTrace(', 'getLastPathSegment(']: self.assertNotIn(v,C)
 def test_picker_and_clear(self):
  for v in ['ACTION_OPEN_DOCUMENT','EXTRA_LOCAL_ONLY','FLAG_GRANT_READ_URI_PERMISSION','takePersistableUriPermission(','releasePersistableUriPermission(','getPersistedUriPermissions()']:self.assertIn(v,C)
 def test_explicit_fd_play(self):
  for v in ['openFileDescriptor(', 'prepareAsync()', 'p.setDataSource(fd.getFileDescriptor())','MEDIA_INFO_VIDEO_RENDERING_START','MEDIA_TRACK_TYPE_VIDEO','p.setVolume(0f,0f)','checkUriPermission(','getCurrentPosition()','FLAG_SECURE']:self.assertIn(v,C)
 def test_no_text_processing_or_autoplay_on_share(self):
  a=C.index('void receive(') if 'void receive(' in C else -1; b=C.index('void picker(') if 'void picker(' in C else -1;self.assertGreaterEqual(a,0);self.assertGreater(b,a)
  for token in ['play(', 'openFileDescriptor(', 'prepareAsync()', 'getType(u)', 'takePersistableUriPermission(', 'EXTRA_TEXT']:self.assertNotIn(token,C[a:b])
if __name__=='__main__':unittest.main(verbosity=2)
