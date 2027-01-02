"""Sample public Pages routes and check static response identity without following redirects."""
import argparse
import json
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from http.client import HTTPException
from pathlib import Path
from time import perf_counter
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASE = 'https://maininimassimo-bit.github.io/digital-stargate-manual/'
HEADINGS = {
    '': 'Dal cielo al dato, in un\u2019unica vista.',
    'status/': 'Observatory Status',
    'roadmap/': 'Programma architetturale e percorso evolutivo',
    'analytics/': 'Digital StarGate Analytics',
    'mission-control/': 'Centro di controllo della piattaforma scientifica',
    'observation-planner/': 'Observation Planner',
}
ROUTES = tuple(HEADINGS)
LIMIT = 2_000_000


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class Identity(HTMLParser):
    def __init__(self):
        super().__init__()
        self.pages = []
        self.canonicals = []
        self.headings = []
        self.heading_count = 0
        self.title_parts = None
        self.closed = False

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if 'data-dsg-page' in values:
            self.pages.append(values['data-dsg-page'])
        if tag == 'link' and 'canonical' in (values.get('rel') or '').lower().split():
            self.canonicals.append(values.get('href'))
        if tag == 'h1':
            self.heading_count += 1
            self.title_parts = []
        elif tag == 'br' and self.title_parts is not None:
            self.title_parts.append(' ')

    def handle_data(self, data):
        if self.title_parts is not None:
            self.title_parts.append(data)

    def handle_endtag(self, tag):
        if tag == 'h1' and self.title_parts is not None:
            # Material adds a trailing permalink to Markdown headings.
            title = ''.join(self.title_parts).strip().removesuffix('\u00b6')
            self.headings.append(' '.join(title.split()))
            self.title_parts = None
        if tag == 'html':
            self.closed = True


def diagnostics(headers):
    # Never copy arbitrary header values or provider identifiers into logs.
    def seconds(name):
        raw = headers.get(name, '').strip()
        return int(raw) if re.fullmatch('[0-9]{1,9}', raw) else None

    cache = headers.get('X-Cache', '').strip().upper()
    return dict(cache=cache if cache in ('HIT', 'MISS') else ('other' if cache else None),
                age_s=seconds('Age'), retry_after_s=seconds('Retry-After'),
                request_id_present=bool(headers.get('X-GitHub-Request-Id')),
                via_present=bool(headers.get('Via')))


def sample(route, open_url):
    url = BASE + route
    row = {'route': route or '/', 'sample_at': datetime.now(timezone.utc).isoformat(), 'ok': False}
    started = perf_counter()
    try:
        request = Request(url, headers={'User-Agent': 'Digital-StarGate-BKL050-availability/1.3'})
        with open_url(request, timeout=15) as response:
            row.update(status=response.status, diagnostics=diagnostics(response.headers))
            body = response.read(LIMIT + 1)
            final = response.geturl()
            row.update(final_url=final if final == url else None,
                       bytes_read=len(body), html=response.headers.get_content_type() == 'text/html',
                       content_marker=b'Digital StarGate' in body or b'Digital Stargate' in body,
                       hsts=bool(response.headers.get('Strict-Transport-Security')),
                       csp_header=bool(response.headers.get('Content-Security-Policy')),
                       referrer_header=bool(response.headers.get('Referrer-Policy')))
            parser = Identity()
            parser.feed(body.decode('utf-8'))
            parser.close()
            length = response.headers.get('Content-Length')
            row.update(canonical_match=parser.canonicals == [url],
                       page_match=parser.pages == [route + 'index.md'],
                       heading=parser.heading_count == 1 and parser.headings == [HEADINGS[route]],
                       complete=parser.closed and len(body) <= LIMIT and
                       (length is None or length.strip() == str(len(body))))
            row['ok'] = response.status == 200 and final == url and all(
                row[key] for key in ('html', 'content_marker', 'canonical_match', 'page_match', 'heading', 'complete'))
    except HTTPError as exc:
        row.update(status=exc.code, error='HTTPError', diagnostics=diagnostics(exc.headers or {}))
        exc.close()
    except (URLError, OSError, HTTPException, UnicodeError) as exc:
        # Do not log exception messages, URLs or response content.
        kind = next(cls.__name__ for cls in (TimeoutError, URLError, HTTPException, OSError, UnicodeError)
                    if isinstance(exc, cls))
        row.update(error=kind)
    row['elapsed_ms'] = round((perf_counter() - started) * 1000)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--strict', action='store_true', help='Fail after saving any unsuccessful sample')
    args = parser.parse_args()
    opener = build_opener(NoRedirect())
    rows = [sample(route, opener.open) for route in ROUTES]
    result = {'scope': 'Public static HTML GET, six routes, elapsed includes network/download. No SLA or continuous uptime inference.',
              'rows': rows}
    with args.output.open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(result) + '\n')
    print(json.dumps(result, indent=2))
    if args.strict and not all(row['ok'] for row in rows):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
