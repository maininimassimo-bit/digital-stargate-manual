"""Read-only inspection of PDF structural accessibility indicators."""
import argparse
import json
from pathlib import Path
from pypdf import PdfReader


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
    args = parser.parse_args()
    rows = [inspect_pdf(path, args.site) for path in sorted(args.site.rglob('*.pdf'))]
    result = {'scope': 'PDF structure indicators; presence does not establish PDF/UA or WCAG conformance', 'pdfs': rows}
    args.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'total':len(rows), 'errors':sum('error_type' in r for r in rows),
                      'missing_title':sum(r.get('title') is False for r in rows),
                      'missing_language':sum(r.get('language') is False for r in rows),
                      'missing_structure':sum(r.get('struct_tree') is False for r in rows),
                      'no_marked_flag':sum(r.get('marked') is False for r in rows),
                      'pages_without_extractable_text':sum(r.get('pages',0)-r.get('pages_with_extractable_text',0) for r in rows)}, indent=2))


if __name__ == '__main__':
    main()
