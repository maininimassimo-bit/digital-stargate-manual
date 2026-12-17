"""Regressions for BKL-050 priority metadata and web logo delivery."""
import argparse
import importlib.util
from pathlib import Path
from html.parser import HTMLParser
from struct import unpack

import yaml

SPEC = importlib.util.spec_from_file_location('bkl050_static', Path(__file__).with_name('audit-bkl050-static.py'))
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class MetadataPage(module.Page):
    def __init__(self):
        super().__init__()
        self.description_count = 0

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        if tag == 'meta' and (dict(attrs).get('name') or '').lower() == 'description':
            self.description_count += 1


class BrandReferences(HTMLParser):
    def __init__(self):
        super().__init__()
        self.logo = False
        self.favicon = False

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'img' and (values.get('src') or '').endswith('/dsg-brand-mark-web.png'):
            self.logo = True
        if tag == 'link' and values.get('rel') == 'icon' and (values.get('href') or '').endswith('/dsg-brand-mark-web.png'):
            self.favicon = True


def verify_web_logo(site, pages):
    asset = site / 'assets/images/dsg-brand-mark-web.png'
    data = asset.read_bytes()
    assert data.startswith(b'\x89PNG\r\n\x1a\n'), 'Web logo must be PNG'
    assert unpack('>II', data[16:24]) == (192, 192), 'Unexpected web logo dimensions'
    assert len(data) <= 64 * 1024, 'Web logo exceeds byte budget'
    for name in pages:
        refs = BrandReferences()
        refs.feed((site / name).read_text(encoding='utf-8'))
        assert refs.logo and refs.favicon, f'Web logo or favicon missing: {name}'
    print('PASS: web logo and favicon, 192x192, <=64 KiB')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', type=Path, default=Path('site'))
    args = parser.parse_args()
    config = Path(__file__).resolve().parents[2] / 'mkdocs.yml'
    fallback = yaml.load(config.read_text(encoding='utf-8'), Loader=yaml.BaseLoader)['site_description']
    descriptions = {}
    for name in ('index.html', 'status/index.html', 'analytics/index.html', 'roadmap/index.html',
                 'mission-control/index.html', 'observation-planner/index.html', 'operations/index.html',
                 'portal-map/index.html', 'scientific-image-gallery/index.html', 'scientific-platform/index.html',
                 'scientific-session-catalog/index.html', 'session-comparison/index.html', 'session-reports/index.html',
                 'allsky/index.html', 'documentation/index.html', 'architecture/index.html',
                 'scientific-platform-intelligence/index.html', 'pixinsight-pilot/index.html',
                 'scientific-transient-analysis/index.html', 'scientific-session-detail/index.html',
                 'scientific-data-quality/index.html', 'bkl042-chat/index.html',
                 'ai-post-processing-assistant/index.html', 'anomaly-trend-center/index.html',
                 'equipment-performance/index.html'):
        page = MetadataPage()
        page.feed((args.site / name).read_text(encoding='utf-8'))
        assert page.description.strip(), f'Missing description: {name}'
        assert page.description_count == 1, f'Expected one description: {name}'
        assert page.description.strip() != fallback.strip(), f'Generic site description: {name}'
        descriptions[name] = page.description.strip()
    assert len(set(descriptions.values())) == len(descriptions), 'Priority descriptions must be distinct'
    for name, description in descriptions.items():
        print(f'{name}: {description}')
    print(f'PASS: {len(descriptions)} distinct priority-page descriptions')
    verify_web_logo(args.site, descriptions)


if __name__ == '__main__':
    main()
