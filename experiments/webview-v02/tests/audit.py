"""Static regression/privacy checks, not Android execution. --legacy verifies expected missing controls."""
import pathlib,sys,xml.etree.ElementTree as ET,unittest
base=pathlib.Path(__file__).resolve().parents[1]
if '--legacy' in sys.argv:
 sys.argv.remove('--legacy')
 legacy=base.parent/'webview-v01'
 code=(legacy/'src/lab/connect/probe/MainActivity.java').read_text();m=(legacy/'AndroidManifest.xml').read_bytes()
else:
 code=(base/'src/lab/connect/diag/MainActivity.java').read_text();m=(base/'AndroidManifest.xml').read_bytes()
class Audit(unittest.TestCase):
 def test_both_runtimes_enabled(self):
  for f in ('setJavaScriptEnabled(true)','setDomStorageEnabled(true)'):self.assertIn(f,code)
 def test_nongreedy_touch(self):
  for f in ('ACTION_DOWN','ACTION_UP','super.dispatchTouchEvent(e)'): self.assertTrue(f in code,f)
 def test_lifecycle_and_drawing(self):
  for f in ('.onPause()', '.onResume()', 'isHardwareAccelerated()', 'onRenderProcessGone(', 'onPageCommitVisible(', 'postVisualStateCallback('): self.assertTrue(f in code,f)
 def test_safe_counters(self):
  for f in ('onConsoleMessage(', 'messageLevel()', 'getErrorCode()', 'getStatusCode()', 'isForMainFrame()', 'h.cancel()'): self.assertTrue(f in code,f)
 def test_local_control(self):
  for f in ('readSelfTest()', 'setBlockNetworkLoads(local)', 'setWebContentsDebuggingEnabled(false)'): self.assertTrue(f in code,f)
 def test_no_sensitive_sinks(self):
  for f in ('Log.', 'console.message()', '.message()', '.sourceId()', '.getDescription()', 'getCookie(', 'addJavascriptInterface(', 'evaluateJavascript(', 'getRawX(', 'getX(', '.getRequestHeaders()', '.getResponseHeaders()', 'java.net.', 'setUserAgentString(', '.proceed()', 'getHitTestResult('):self.assertNotIn(f,code)
 def test_only_internet(self):
  root=ET.fromstring(m);a='{http://schemas.android.com/apk/res/android}'
  self.assertEqual(root.get('package') in ['lab.connect.diag','lab.connect.probe'],True)
  self.assertEqual([x.get(a+'name') for x in root.findall('uses-permission')],['android.permission.INTERNET'])
  self.assertEqual(root.find('application').get(a+'debuggable'),'false')
if __name__=='__main__':unittest.main(verbosity=2)
