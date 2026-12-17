"""Capture timestamped, read-only public portal availability samples."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE = 'https://maininimassimo-bit.github.io/digital-stargate-manual/'
ROUTES = ('', 'status/', 'roadmap/', 'analytics/')


def sample(route):
    url = BASE + route
    row = {'route':route or '/', 'sample_at':datetime.now(timezone.utc).isoformat()}
    started = perf_counter()
    try:
        request = Request(url, headers={'User-Agent':'Digital-StarGate-BKL050-availability/1.0'})
        with urlopen(request, timeout=15) as response:
            body = response.read(2_000_001)
            row.update(status=response.status, final_url=response.geturl(), bytes_read=len(body),
                       content_marker=b'Digital StarGate' in body or b'Digital Stargate' in body,
                       hsts=bool(response.headers.get('Strict-Transport-Security')),
                       csp_header=bool(response.headers.get('Content-Security-Policy')),
                       referrer_header=bool(response.headers.get('Referrer-Policy')))
    except HTTPError as exc:
        row.update(status=exc.code, error='HTTPError')
    except (URLError, TimeoutError) as exc:
        row.update(error=type(exc).__name__)
    row['elapsed_ms'] = round((perf_counter()-started)*1000)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    rows = [sample(route) for route in ROUTES]
    result = {'scope':'Public GET samples, elapsed includes network/download; no SLA or continuous uptime inference.', 'rows':rows}
    with args.output.open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(result)+'\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
