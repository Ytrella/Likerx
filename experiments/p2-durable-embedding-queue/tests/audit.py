import pathlib,re,unittest,xml.etree.ElementTree as X
D=pathlib.Path(__file__).resolve().parents[1];f=D/'AndroidManifest.xml';m=X.fromstring(f.read_text()) if f.exists() else X.fromstring('<manifest/>');code='\n'.join(x.read_text() for x in (D/'src').rglob('*.java'));a='{http://schemas.android.com/apk/res/android}'
class Audit(unittest.TestCase):
 def test_only_reboot(self):self.assertEqual([v.get(a+'name') for v in m.findall('uses-permission')],['android.permission.RECEIVE_BOOT_COMPLETED']);self.assertEqual(m.find('application/service').get(a+'permission'),'android.permission.BIND_JOB_SERVICE')
 def test_constraints(self):
  for v in ['setRequiresBatteryNotLow(true)','setRequiresCharging(true)','setPersisted(true)','setPeriodic(','getCurrentThermalStatus()','addThermalStatusListener(','removeThermalStatusListener(','isPowerSaveMode()','EXTRA_BATTERY_LOW','BATTERY_PROPERTY_ENERGY_COUNTER','BATTERY_PROPERTY_CHARGE_COUNTER','BatteryManager.EXTRA_TEMPERATURE']:self.assertIn(v,code)
 def test_guarded_commit(self):
  for v in ['beginTransaction()','setTransactionSuccessful()','q("valid")','q("put")','q("prune")','q("checkpoint")','Rules.pack(','encoder.fingerprint()','cancel.get()']:self.assertIn(v,code)
 def test_diagnostic_format(self):
  self.assertIn('ACTION_CREATE_DOCUMENT',code);self.assertIn('EXTRA_LOCAL_ONLY',code);self.assertIn('TreeMap<String,Long>',code)
 def test_no_secret_sinks(self):
  for v in ['Log.', 'printStackTrace(', 'getMessage()', 'http://','https://','EXTRA_TEXT','WebView','getSharedPreferences(', 'ACTION_SEND','READ_EXTERNAL_STORAGE','android.permission.INTERNET']:self.assertNotIn(v,code)
if __name__=='__main__':unittest.main(verbosity=2)
