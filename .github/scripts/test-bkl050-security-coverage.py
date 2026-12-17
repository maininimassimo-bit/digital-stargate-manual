"""Check document-level policy coverage and conflicting elements in a Pages build."""
import argparse
import json
from html.parser import HTMLParser
from pathlib import Path


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.generator = False
        self.policies = []
        self.referrers = []
        self.restricted = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'meta':
            if values.get('name') == 'generator' and 'mkdocs' in (values.get('content') or '').lower():
                self.generator = True
            if (values.get('http-equiv') or '').lower() == 'content-security-policy':
                self.policies.append(values.get('content'))
            if (values.get('name') or '').lower() == 'referrer':
                self.referrers.append(values.get('content'))
        elif tag in ('base', 'object', 'embed'):
            self.restricted.append(tag)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    generated, excluded, failures = 0, [], []
    for path in sorted(args.site.rglob('*.html')):
        doc = Document()
        doc.feed(path.read_text(encoding='utf-8'))
        relative = path.relative_to(args.site).as_posix()
        if not doc.generator:
            excluded.append(relative)
            continue
        generated += 1
        if doc.policies != ["base-uri 'none'; object-src 'none'"] or doc.referrers != ['strict-origin-when-cross-origin'] or doc.restricted:
            failures.append({'path': relative, 'policy': doc.policies, 'referrer': doc.referrers, 'restricted':doc.restricted})
    result = {'scope':'Generated MkDocs HTML; legacy and independent raw pages excluded. No response-header assertion.', 'generated':generated, 'excluded':excluded, 'failures':failures}
    args.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result, indent=2))
    if not generated or failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
