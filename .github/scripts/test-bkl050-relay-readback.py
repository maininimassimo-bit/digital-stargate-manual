"""Exercise repository publishers and the hosted relay handler only on loopback."""
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import http.client
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import threading
from unittest.mock import patch
import uuid


def read(port, path):
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
    try:
        conn.request('GET', path)
        response = conn.getresponse()
        assert response.getheader('Cache-Control') == 'no-store'
        return response.status, response.read()
    finally:
        conn.close()


def submit(port, route, data):
    key = data.get('source_correlation_id', data.get('correlation_id'))
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
    try:
        conn.request('POST', route, json.dumps(data).encode(), {
            'Content-Type': 'application/json', 'Authorization': 'Bearer synthetic-only',
            'Idempotency-Key': key})
        response = conn.getresponse()
        return response.status, json.loads(response.read())
    finally:
        conn.close()


def verify_order(port, route, saved, store):
    key = 'source_correlation_id' if 'source_correlation_id' in saved else 'correlation_id'
    instant = dt.datetime.now(dt.timezone.utc)
    def sample(seconds):
        item = dict(saved, quality='CURRENT')
        item[key] = str(uuid.uuid4())
        item['observed_at_utc'] = (instant + dt.timedelta(seconds=seconds)).isoformat()
        item['fresh_until_utc'] = (instant + dt.timedelta(minutes=3)).isoformat()
        return item

    latest = sample(-5)
    older = sample(-35)
    offset = dt.timezone(dt.timedelta(hours=2))
    older['observed_at_utc'] = (instant - dt.timedelta(seconds=35)).astimezone(offset).isoformat()
    if 'safety' in older:
        latest['safety'] = dict(saved['safety'], observed_state='UNSAFE')
        older['safety'] = dict(saved['safety'], observed_state='SAFE')
    else:
        older['summary'] = dict(state='HEALTHY', reason='ALL_REQUIRED_SIGNALS_HEALTHY', score=100)
    assert submit(port, route, latest)[0] == 202
    status, result = submit(port, route, older)
    stored = json.loads(read(port, route)[1])
    print(route, 'older', status, 'latest retained', stored[key] == latest[key])
    assert status == 409 and result['error'] == 'older_snapshot'
    assert stored == latest
    assert submit(port, route, latest)[0] == 202
    conflict = dict(older, observed_at_utc=latest['observed_at_utc'])
    shifted = (instant - dt.timedelta(seconds=5)).astimezone(offset).isoformat()
    reused = dict(sample(-1), **{key: latest[key]})
    for case, candidate in [('same-key', dict(conflict, **{key: latest[key]})),
                            ('distinct-key', conflict),
                            ('equivalent-offset', dict(conflict, observed_at_utc=shifted)),
                            ('reused-key', reused)]:
        code, result = submit(port, route, candidate)
        retained = json.loads(read(port, route)[1]) == latest
        print(route, case, code, 'latest retained', retained)
        assert code == 409 and result == {'error': 'snapshot_conflict'} and retained
    for invalid in (sample(60), dict(sample(-2), observed_at_utc='2026-01-01T00:00:00')):
        assert submit(port, route, invalid)[0] == 422
        assert json.loads(read(port, route)[1]) == latest
    concurrent = [sample(i) for i in (-3, -1, -4, -2)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(pool.map(lambda item: submit(port, route, item), concurrent))
    assert all(code in (202, 409) for code, _ in responses)
    assert responses[1][0] == 202
    assert json.loads(read(port, route)[1]) == concurrent[1]
    channel = 'eagle_health' if 'host' in saved else 'observatory_status'
    stats = json.loads(read(port, '/health')[1])['channels'][channel]
    assert stats['last_correlation_id'] == concurrent[1][key]
    tied = [sample(0) for _ in range(4)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(pool.map(lambda item: submit(port, route, item), tied))
    assert sorted(code for code, _ in responses) == [202, 409, 409, 409]
    winner = next(item for item, (code, _) in zip(tied, responses) if code == 202)
    assert json.loads(read(port, route)[1]) == winner
    os.utime(store, (946684800, 946684800))
    before = store.stat().st_mtime_ns
    status, receipt = submit(port, route, winner)
    assert status == 202 and receipt == {'result': 'accepted', 'channel': channel, 'correlation_id': winner[key]}
    assert store.stat().st_mtime_ns == before
    assert json.loads(read(port, '/health')[1])['channels'][channel]['last_correlation_id'] == winner[key]
    print(route, 'replay, invalid times, concurrent writes, ties and latest readback PASS')


def exercise(folder):
    env = dict(DSG_TELEMETRY_INGEST_TOKEN='synthetic-only', DSG_RELAY_AUTHORIZED_SOURCE='TEST-PUBLISHER',
               DSG_RELAY_STORE_PATH=str(folder / 'status.json'),
               DSG_RELAY_EAGLE_HEALTH_STORE_PATH=str(folder / 'health.json'),
               DSG_RELAY_SESSION_COMPLETED_SHADOW_STORE_PATH=str(folder / 'unused.ndjson'))
    with patch.dict(os.environ, env, clear=True):
        relay = runpy.run_path('infrastructure/telemetry-relay/app.py')
    with relay['ThreadingHTTPServer'](('127.0.0.1', 0), relay['Handler']) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            run_cases(folder, server.server_port)
        finally:
            server.shutdown()
            thread.join()


def run_cases(folder, port):
    shells = ('pwsh', 'powershell.exe') if os.name == 'nt' else ('pwsh',)
    routes = {'EagleHealth': '/v1/eagle-health', 'ObservatoryStatus': '/v1/observatory-status'}
    expected = {}
    failures = []
    for route in routes.values():
        assert read(port, route)[0] == 404
    for shell in shells:
        for encoding, label in [('ASCII', 'test'), ('UTF8', 'Unità °C – cielo ☀'), ('BOM', 'Attività °C')]:
            for channel, route in routes.items():
                now = dt.datetime.now(dt.timezone.utc)
                data = dict(observed_at_utc=now.isoformat(), fresh_until_utc=(now+dt.timedelta(minutes=3)).isoformat())
                key = str(uuid.uuid4())
                if channel == 'EagleHealth':
                    data.update(schema_version='1.0', host='TEST-PUBLISHER', source_correlation_id=key,
                                component='DSG.EagleHealthPortalProjection', source_component='DSG.EagleHostHealthCollector',
                                summary=dict(state='UNAVAILABLE', reason='REQUIRED_SIGNAL_NOT_CURRENT', score=None),
                                signals={'cpu': {'data': {'model': label}}},
                                diagnostics=dict(projection_mode='READ_ONLY_PUBLIC', automatic_remediation=False, safety_authority='OUTSIDE_SCOPE'))
                else:
                    data.update(schema_version='1.1', correlation_id=key, source_instance='TEST-PUBLISHER',
                                observatory={'name': label}, safety=dict(observed_state='UNKNOWN', authority='LOCAL_SAFETY_AUTHORITY'))
                path = folder / 'projection.json'
                raw = json.dumps(data, ensure_ascii=False).encode('utf-8')
                path.write_bytes(b'\xef\xbb\xbf' + raw if encoding == 'BOM' else raw)
                result = subprocess.run([shell, '-NoProfile', '-File', f'scripts/telemetry/Publish-{channel}Telemetry.ps1',
                    '-ProjectionPath', str(path), '-Endpoint', f'http://127.0.0.1:{port}{route}',
                    '-BearerToken', 'synthetic-only', '-MaxRetries', '0'], env=dict(os.environ, COMPUTERNAME='TEST-PUBLISHER'),
                    timeout=15, capture_output=True)
                accepted = result.returncode == 0 and key.encode() in result.stdout
                status, stored = read(port, route)
                matched = status == 200 and stored == raw
                case = f"{shell} {channel} {encoding} accepted={accepted} identical={matched}"
                print(case)
                if not accepted or not matched:
                    failures.append(case)
                expected[route] = stored
                for other, snapshot in expected.items():
                    assert read(port, other) == (200, snapshot)
    assert not failures, failures
    status, body = read(port, '/health')
    stats = json.loads(body)
    assert status == 200 and stats['accepted'] == len(shells)*6 and stats['rejected'] == 0
    for channel, filename in [('EagleHealth', 'health.json'), ('ObservatoryStatus', 'status.json')]:
        route = routes[channel]
        store = folder / filename
        saved = json.loads(store.read_bytes())
        counter = stats['channels']['eagle_health' if channel == 'EagleHealth' else 'observatory_status']
        assert counter['accepted'] == len(shells)*3
        assert counter['last_correlation_id'] == saved.get('source_correlation_id', saved.get('correlation_id'))
        saved.update(observed_at_utc='2020-01-01T00:00:00Z', fresh_until_utc='2020-01-01T00:01:00Z')
        store.write_text(json.dumps(saved), encoding='utf-8')
        status, body = read(port, route)
        assert status == 404 and json.loads(body)['error'] == 'snapshot_unavailable'
        print(channel, 'expired=404')
        verify_order(port, route, saved, store)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as directory:
        exercise(Path(directory))
