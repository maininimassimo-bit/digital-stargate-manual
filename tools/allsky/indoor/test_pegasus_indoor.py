import json, sqlite3, tempfile, time, unittest
from pathlib import Path
from datetime import datetime, timezone
from pegasus_indoor import project
class ProjectionTest(unittest.TestCase):
    def test_projection(self):
        # Fixed epoch is exactly representable; avoid datetime microsecond rounding at the TTL boundary.
        now=1796670000.0
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            path=Path(tmp)/'test.sqlite3'
            db=sqlite3.connect(path)
            db.execute('CREATE TABLE samples(ts REAL PRIMARY KEY,payload TEXT NOT NULL)')
            value={'temperature':12.5,'humidity':65,'serial_connected':True,
                   'measured_at':datetime.fromtimestamp(now,timezone.utc).isoformat(),
                   'secret':'must-not-leak','a_pwm':255}
            def write(data=value, epoch=now):
                db.execute('DELETE FROM samples')
                db.execute('INSERT INTO samples VALUES(?,?)',(epoch,json.dumps(data)))
                db.commit()
            write()
            result=project(path,now)
            self.assertEqual(result['state'],'CURRENT')
            self.assertEqual(set(result),{'source','location','state','measured_at','fresh_until','temperature_c','humidity_pct'})
            self.assertEqual(project(path,now+180)['state'],'UNAVAILABLE')
            self.assertEqual(project(path,now-6)['state'],'UNAVAILABLE')
            for change in ({'humidity':101},{'temperature':True},{'serial_connected':False},{'humidity':None},{'measured_at':'bad'}):
                write(dict(value,**change))
                self.assertEqual(project(path,now)['state'],'UNAVAILABLE')
            self.assertEqual(project(Path(tmp)/'missing',now)['state'],'UNAVAILABLE')
            db.close()
if __name__=='__main__': unittest.main()
