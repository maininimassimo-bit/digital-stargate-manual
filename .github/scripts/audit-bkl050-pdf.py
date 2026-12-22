"""Read-only inspection of PDF structural accessibility indicators."""
from datetime import datetime, timezone
from hashlib import sha256
from http.client import HTTPException
from urllib.parse import quote
from urllib.request import build_opener, HTTPRedirectHandler, Request
from urllib.error import HTTPError

import argparse
import json
from pathlib import Path
from pypdf import PdfReader


PAGES = 'https://maininimassimo-bit.github.io/digital-stargate-manual/'


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def published_copy(path, root, opener):
    expected = path.read_bytes()
    url = PAGES + quote(path.relative_to(root).as_posix())
    result = dict(utc=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                  sha256=sha256(expected).hexdigest(), matched=False)
    try:
        request = Request(url, headers={'User-Agent': 'Digital-StarGate-Docs-LinkCheck/1.0'})
        with opener.open(request, timeout=15) as response:
            result.update(status=response.status, mime=response.headers.get_content_type())
            data = response.read(len(expected) + 1)
            result['matched'] = (response.status == 200 and result['mime'] == 'application/pdf'
                                 and data.startswith(b'%PDF-') and data == expected)
    except HTTPError as exc:
        result.update(status=exc.code, error_type='HTTPError')
        exc.close()
    except (OSError, HTTPException) as exc:
        result['error_type'] = type(exc).__name__
    return result

def inspect_pdf(path, root):
    row = {'path': path.relative_to(root).as_posix(), 'bytes': path.stat().st_size}
    try:
        reader = PdfReader(path)
        catalog = reader.trailer['/Root']
        mark_info = catalog.get('/MarkInfo')
        mark_info = mark_info.get_object() if mark_info else {}
        row.update(pages=len(reader.pages), title=bool(reader.metadata and reader.metadata.title),
                   language=bool(catalog.get('/Lang')), struct_tree=bool(catalog.get('/StructTreeRoot')),
                   marked=bool(mark_info.get('/Marked', False)),
                   pages_with_extractable_text=sum(bool((page.extract_text() or '').strip()) for page in reader.pages))
    except Exception as exc:
        row['error_type'] = type(exc).__name__
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--compare-pages', action='store_true', help='GET each PDF from the public portal')
    args = parser.parse_args()
    rows = [inspect_pdf(path, args.site) for path in sorted(args.site.rglob('*.pdf'))]
    if args.compare_pages:
        if not rows:
            parser.error('No PDFs to compare')
        opener = build_opener(NoRedirect())
        for row in rows:
            row['public'] = published_copy(args.site / row['path'], args.site, opener)
    result = {'scope': 'PDF structure indicators; presence does not establish PDF/UA or WCAG conformance', 'pdfs': rows}
    args.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'total':len(rows), 'errors':sum('error_type' in r for r in rows),
                      'missing_title':sum(r.get('title') is False for r in rows),
                      'missing_language':sum(r.get('language') is False for r in rows),
                      'missing_structure':sum(r.get('struct_tree') is False for r in rows),
                      'no_marked_flag':sum(r.get('marked') is False for r in rows),
                      'pages_without_extractable_text':sum(r.get('pages',0)-r.get('pages_with_extractable_text',0) for r in rows)}, indent=2))

    if args.compare_pages:
        matched = sum(r['public']['matched'] for r in rows)
        print(f'Pages PDF matches: {matched}/{len(rows)}')
        if matched != len(rows) or any('error_type' in r for r in rows):
            raise SystemExit(1)


if __name__ == '__main__':
    main()
