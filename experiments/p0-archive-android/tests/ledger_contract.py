"""Run verbatim SQLite fragments from Android source on a temporary host database, not SAF."""
from pathlib import Path
import re,sqlite3,tempfile,unittest
C=(Path(__file__).resolve().parents[1]/'src/lab/connect/archiveinbox/Inbox.java').read_text()
def find(pre):
 hits=[s for s in re.findall(r'"([^"\n]*)"',C) if s.startswith(pre)]
 assert len(set(hits))==1,pre
 return hits[0]
class Contract(unittest.TestCase):
 def test_actual_android_sql_counts(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'fake';d=sqlite3.connect(p)
   for pre in ('CREATE TABLE meta','INSERT INTO meta','CREATE TABLE obs','CREATE TABLE receipt'):d.execute(find(pre))
   with d:
    for k,expect in [('fixture-a',1),('fixture-a',0),('fixture-b',1)]:
     d.execute(find('INSERT OR IGNORE INTO receipt'),(k,));self.assertEqual(d.execute(find('SELECT changes()')).fetchone()[0],expect)
   d.close();d=sqlite3.connect(p);self.assertEqual(d.execute(find('SELECT COUNT(*) FROM receipt')).fetchone()[0],2)
   with d:d.execute(find('DELETE FROM receipt'))
   self.assertEqual(d.execute(find('SELECT COUNT(*) FROM receipt')).fetchone()[0],0);d.close()
if __name__=='__main__':unittest.main(verbosity=2)
