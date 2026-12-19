"""Windows integration check for the two publishers. Run from repository root."""
import datetime as dt
import json
import os
import subprocess
import tempfile
import threading
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


class Receipt(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        item = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        key = item.get('source_correlation_id', item.get('correlation_id'))
        if key != self.headers.get('Idempotency-Key'):
            self.send_error(400)
            return
        self.server.calls += 1
        data = {'result': 'accepted', 'correlation_id': key}
        if self.path != '/local':
            data['channel'] = 'eagle_health' if 'host' in item else 'observatory_status'
        if self.path == '/mismatch':
            data['correlation_id'] = 'different'
        body = json.dumps(data).encode()
        self.send_response(202)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if not __debug__:
    raise RuntimeError("Run without Python optimization so checks remain enabled")

with tempfile.TemporaryDirectory() as folder, HTTPServer(('127.0.0.1', 0), Receipt) as server:
    server.calls = 0
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        for shell in ('pwsh', 'powershell.exe'):
            for channel in ('EagleHealth', 'ObservatoryStatus'):
                now = dt.datetime.now(dt.timezone.utc)
                data = dict(observed_at_utc=now.isoformat(), fresh_until_utc=(now+dt.timedelta(minutes=3)).isoformat())
                key = str(uuid.uuid4())
                if channel == 'EagleHealth':
                    data.update(schema_version='1.0', host='TEST-PUBLISHER', source_correlation_id=key,
                                component='DSG.EagleHealthPortalProjection', source_component='DSG.EagleHostHealthCollector',
                                summary=dict(state='UNAVAILABLE', reason='REQUIRED_SIGNAL_NOT_CURRENT', score=None),
                                diagnostics=dict(projection_mode='READ_ONLY_PUBLIC', automatic_remediation=False, safety_authority='OUTSIDE_SCOPE'))
                else:
                    data.update(schema_version='1.1', correlation_id=key, safety=dict(observed_state='UNKNOWN', authority='LOCAL_SAFETY_AUTHORITY'))
                path = Path(folder) / 'projection.json'
                path.write_text(json.dumps(data), encoding='utf8')
                for case in ('match','mismatch','local'):
                    before = server.calls
                    result = subprocess.run([shell, '-NoProfile', '-File', f'scripts/telemetry/Publish-{channel}Telemetry.ps1',
                        '-ProjectionPath', str(path), '-Endpoint', f'http://127.0.0.1:{server.server_port}/{case}',
                        '-BearerToken', 'synthetic-only', '-MaxRetries', '1'], env=dict(os.environ, COMPUTERNAME='TEST-PUBLISHER'),
                        timeout=15, capture_output=True)
                    expected = case == 'match' or (case == 'local' and channel == 'ObservatoryStatus')
                    assert server.calls == before + 1
                    if expected:
                        assert result.returncode == 0 and key.encode() in result.stdout, result.stderr[:300]
                    else:
                        assert result.returncode != 0 and b'Invalid relay receipt' in result.stderr, result.stderr[:300]
                    print(shell, channel, case, 'accepted' if expected else 'unconfirmed')
    finally:
        server.shutdown()
        thread.join()
