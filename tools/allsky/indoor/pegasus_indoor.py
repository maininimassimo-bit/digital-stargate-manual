from contextlib import closing
import json
import math
import sqlite3
import time
from datetime import datetime
from pathlib import Path

DATABASE = Path('/var/lib/dsg-pegasus/telemetry.sqlite3')
MAX_AGE = 180

def project(database=DATABASE, now=None):
    """Allowlisted indoor environmental projection; no serial access or commands."""
    now = time.time() if now is None else now
    unavailable = {'source': 'Pegasus', 'location': 'Interno cupola',
                   'state': 'UNAVAILABLE', 'measured_at': None,
                   'fresh_until': None, 'temperature_c': None, 'humidity_pct': None}
    try:
        with closing(sqlite3.connect(Path(database).resolve().as_uri() + '?mode=ro', uri=True, timeout=1)) as db:
            row = db.execute('SELECT ts, payload FROM samples ORDER BY ts DESC LIMIT 1').fetchone()
        if row is None:
            return unavailable
        epoch, raw = row
        data = json.loads(raw)
        stamp = data.get('measured_at')
        observed = datetime.fromisoformat(stamp.replace('Z', '+00:00'))
        if observed.tzinfo is None:
            return unavailable
        measured = observed.timestamp()
        temp, humidity = data.get('temperature'), data.get('humidity')
        valid_number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
        if (not all(valid_number(v) for v in (epoch, measured, temp, humidity))
                or data.get('serial_connected') is not True
                or abs(epoch - measured) > 5 or measured > now + 5
                or now >= measured + MAX_AGE or not -80 <= temp <= 100
                or not 0 <= humidity <= 100):
            return unavailable
        return dict(unavailable, state='CURRENT', measured_at=stamp,
                    fresh_until=measured + MAX_AGE,
                    temperature_c=temp, humidity_pct=humidity)
    except (OSError, sqlite3.Error, ValueError, TypeError, AttributeError, OverflowError):
        return unavailable
