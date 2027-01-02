"""Validate public page identity on local build output and negative controls."""
import io
import json
import re
import runpy
import sys
import tempfile
from email.message import Message
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

audit = runpy.run_path(str(Path(__file__).with_name('audit-bkl050-availability.py')))
site = Path(sys.argv[1])
base = audit['BASE']
routes = audit['ROUTES']
assert routes == ('', 'status/', 'roadmap/', 'analytics/', 'mission-control/', 'observation-planner/')
pages = {route: (site / route / 'index.html').read_bytes() for route in routes}


class Response(io.BytesIO):
    def __init__(self, body, url, mime='text/html', status=200):
        super().__init__(body)
        self.url = url
        self.status = status
        self.headers = Message()
        self.headers['Content-Type'] = mime
        self.headers['Content-Length'] = str(len(body))

    def geturl(self):
        return self.url


def check(route, body, **kwargs):
    response = Response(body, **{'url': base + route, **kwargs})
    return audit['sample'](route, lambda request, timeout: response)


for route in routes:
    assert check(route, pages[route])['ok'], route
    for replacement in (b'<h1></h1>', b'<h1> &nbsp; </h1>',
                        b'<h1><a class="headerlink">&para;</a></h1>',
                        b'<h1>Wrong page</h1>', b'<h1>Wrong page',
                        b'<h1>Duplicate</h1>' + re.search(rb'<h1\b.*?</h1>', pages[route], re.S)[0]):
        changed = re.sub(rb'<h1\b.*?</h1>', replacement, pages[route], count=1, flags=re.S)
        result = check(route, changed)
        assert result['page_match'] and result['canonical_match'] and result['complete']
        assert not result['heading'] and not result['ok'], (route, replacement)
    for other in routes:
        if other != route:
            result = check(route, pages[other])
            assert result['content_marker'] and not result['page_match'] and not result['ok']
    error = check(route, (site / '404.html').read_bytes())
    assert error['content_marker'] and not error['ok']
    assert not check(route, pages[route].split(b'</html>')[0])['ok']
    assert not check(route, pages[route], mime='text/plain')['ok']
    assert not check(route, pages[route], status=503)['ok']
    assert not check(route, pages[route], url=base + 'other/')['ok']
    assert not check(route, pages[route] + bytes(audit['LIMIT']))['ok']
    assert not check(route, b'\xff')['ok']


def unavailable(request, timeout):
    headers = {'Age': '0', 'Retry-After': '120', 'X-Cache': 'miss', 'Via': 'private',
               'Set-Cookie': 'private', 'X-GitHub-Request-Id': 'private'}
    raise HTTPError(request.full_url, 503, 'private', headers, None)


failure = audit['sample']('', unavailable)
assert failure['status'] == 503 and not failure['ok'] and 'private' not in json.dumps(failure)
assert failure['diagnostics'] == dict(cache='MISS', age_s=0, retry_after_s=120,
                                      request_id_present=True, via_present=True)
assert audit['diagnostics']({'Age': '9999999999', 'Retry-After': 'Wed, 21 Oct 2015 07:28:00 GMT',
                             'X-Cache': 'private'}) == dict(cache='other', age_s=None,
    retry_after_s=None, request_id_present=False, via_present=False)


def mock_open(request, timeout):
    route = request.full_url.removeprefix(base)
    if route == '':
        raise HTTPError(request.full_url, 302, 'redirect', {}, None)
    if route == 'status/':
        raise TimeoutError()
    return Response(pages[route], request.full_url)


with tempfile.TemporaryDirectory() as work:
    report = Path(work) / 'samples.jsonl'
    with patch('urllib.request.OpenerDirector.open', side_effect=mock_open), \
            patch.object(sys, 'argv', ['audit', '--strict', '--output', str(report)]), \
            patch('sys.stdout', new=io.StringIO()):
        try:
            audit['main']()
        except SystemExit as exc:
            assert exc.code == 1
        else:
            raise AssertionError('Strict mode accepted failed samples')
    probe = report.read_text(encoding='utf-8')
    rows = json.loads(probe)['rows']
    assert [row['ok'] for row in rows] == [False, False, True, True, True, True]
    assert rows[0]['status'] == 302 and rows[1]['error'] == 'TimeoutError'
# Exercise the exact probe output through the history reader, including a partial HTTP 200.
class Interrupted(Response):
    def read(self, size):
        raise ConnectionResetError('private')


history = runpy.run_path(str(Path(__file__).with_name('bkl050-observation-history.py')))
rows[0] = audit['sample']('', lambda request, timeout: Interrupted(b'', base))
rows[2] = check('roadmap/', b'\xff')
report = json.dumps(dict(scope=json.loads(probe)['scope'], rows=rows), indent=2)
assert 'private' not in report
log = '\n'.join('compare\tSTEP\t2026-12-21T07:00:00Z '+line for line in report.splitlines())
observations = history['extract'](log, include_errors=True)
assert [r['status'] for r in observations] == [200, None, 200, 200, 200, 200]
assert [r['outcome'] for r in observations] == ['read_error', 'request_error', 'decode_error', 'ok', 'ok', 'ok']
print('PASS: six route identities, wrong pages, 404 with status 200, incomplete and invalid responses, strict reporting')
