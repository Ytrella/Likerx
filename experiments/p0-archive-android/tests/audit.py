from pathlib import Path
import unittest,xml.etree.ElementTree as X
D=Path(__file__).resolve().parents[1];f=D/'AndroidManifest.xml';m=X.fromstring(f.read_text()) if f.exists() else X.fromstring('<manifest/>');src='\n'.join(x.read_text() for x in (D/'src').rglob('*.java'));a='{http://schemas.android.com/apk/res/android}'
class Audit(unittest.TestCase):
 def test_only_normal_reboot_permission(self):self.assertEqual([x.get(a+'name') for x in m.findall('uses-permission')],['android.permission.RECEIVE_BOOT_COMPLETED'])
 def test_service_guard_and_no_backup(self):self.assertIsNotNone(m.find('application'));self.assertEqual(m.find('application').get(a+'allowBackup'),'false');self.assertEqual(m.find('application/service').get(a+'permission'),'android.permission.BIND_JOB_SERVICE')
 def test_read_only_saf(self):
  for s in ('ACTION_OPEN_DOCUMENT_TREE','EXTRA_LOCAL_ONLY','takePersistableUriPermission(u,READ)','releasePersistableUriPermission','getPersistedUriPermissions','buildChildDocumentsUriUsingTree','buildDocumentUriUsingTree','FLAG_PARTIAL','EXTRA_LOADING'):self.assertIn(s,src)
 def test_fixture_only(self):
  for s in ('com.android.externalstorage.documents','LikerxInboxLab','Gate.slot(','Gate.sizeAllowed(','Gate.readBounded(','Gate.inspect(','Gate.ready('):self.assertIn(s,src)
 def test_background_contract(self):
  for s in ('setPeriodic(','setPersisted(true)','JobScheduler.RESULT_SUCCESS','jobFinished(','onStopJob(','CancellationSignal','getPendingJob('):self.assertIn(s,src)
 def test_private_receipts(self):
  for s in ('INSERT OR IGNORE INTO receipt','beginTransaction()','endTransaction()','setTransactionSuccessful()','epoch'):self.assertIn(s,src)
 def test_no_sensitive_sinks(self):
  for s in ('android.permission.INTERNET','FLAG_GRANT_WRITE_URI_PERMISSION','WebView','Log.','getPath()','getLastPathSegment','getSharedPreferences(','ACTION_SEND','http://','https://','openOutputStream(','createDocument(','deleteDocument(','getMessage()','printStackTrace('):self.assertNotIn(s,src)
if __name__=='__main__':unittest.main(verbosity=2)
