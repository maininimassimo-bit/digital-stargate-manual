"""Inventory a built portal; observations are not WCAG conformance claims."""
import argparse
import collections
import json
from html.parser import HTMLParser
from pathlib import Path
import xml.etree.ElementTree as ET


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_title = False
        self.title = ''
        self.description = ''
        self.canonical = ''
        self.lang = ''
        self.noindex = False
        self.images_without_alt = 0
        self.image_count = 0
        self.h1_count = 0

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'title':
            self.in_title = True
        elif tag == 'html':
            self.lang = values.get('lang') or ''
        elif tag == 'meta':
            if values.get('name', '').lower() == 'description':
                self.description = values.get('content') or ''
            if values.get('name', '').lower() == 'robots':
                self.noindex = 'noindex' in (values.get('content') or '').lower()
        elif tag == 'link' and 'canonical' in (values.get('rel') or '').split():
            self.canonical = values.get('href') or ''
        elif tag == 'img':
            self.image_count += 1
            self.images_without_alt += int('alt' not in values)
        elif tag == 'h1':
            self.h1_count += 1

    def handle_endtag(self, tag):
        if tag == 'title':
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data


def audit(site):
    pages = []
    for path in sorted(site.rglob('*.html')):
        parser = Page()
        parser.feed(path.read_text(encoding='utf-8'))
        pages.append({'path':path.relative_to(site).as_posix(), 'bytes':path.stat().st_size,
                      'title':parser.title.strip(), 'description':parser.description,
                      'canonical':parser.canonical, 'lang':parser.lang, 'noindex':parser.noindex,
                      'images':parser.image_count, 'images_without_alt':parser.images_without_alt,
                      'h1_count':parser.h1_count})
    sitemap = ET.parse(site / 'sitemap.xml')
    urls = [node.text for node in sitemap.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
    descriptions = collections.Counter(page['description'] for page in pages if page['description'])
    return {'scope':'local build, static HTML only', 'pages':pages, 'summary':{
        'html_pages':len(pages), 'sitemap_urls':len(urls), 'unique_sitemap_urls':len(set(urls)),
        'robots_txt':(site/'robots.txt').exists(), 'missing_titles':sum(not p['title'] for p in pages),
        'titles_over_60':sum(len(p['title'])>60 for p in pages),
        'missing_descriptions':sum(not p['description'] for p in pages),
        'pages_with_duplicate_description':sum(n for n in descriptions.values() if n>1),
        'missing_canonical':sum(not p['canonical'] for p in pages),
        'missing_lang':sum(not p['lang'] for p in pages),
        'images_without_alt':sum(p['images_without_alt'] for p in pages),
        'noindex':sum(p['noindex'] for p in pages)}}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--site', required=True, type=Path)
    cli.add_argument('--output', required=True, type=Path)
    args = cli.parse_args()
    result = audit(args.site)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print(json.dumps(result['summary'], indent=2))


if __name__ == '__main__':
    main()
