"""Offline inventory of time-based media candidates in the built portal."""
from functools import lru_cache
import json
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

MEDIA = re.compile(r'\.(?:mpe?g|mp[34]|mov|webm|wav|ogg|og[av]|m4[av]|flac|aac|m3u8|mpd|mjpeg|mjpg|vtt|srt|avi|opus|mkv|gif|apng)$', re.I)
API = re.compile(r"""(?:AudioContext|MediaStream|new\s+(?:window\.)?(?:Audio|AudioContext|MediaSource|MediaStream|RTCPeerConnection)\s*\(|getUserMedia\s*\(|speechSynthesis\.speak|createElement\s*\(\s*['"](?:video|audio|iframe|embed|object)['"])""", re.I)


@lru_cache(maxsize=8192)
def candidate(url):
    if re.match(r'data:(?:audio|video)/', url, re.I):
        return True
    parsed = urlsplit(url)
    return bool(MEDIA.search(unquote(parsed.path)) or
                re.search(r'(^|\.)(youtube\.com|youtube-nocookie\.com|youtu\.be|vimeo\.com)$',
                          parsed.hostname or '', re.I))


# Reviewed external reference, not a player or an in-page audio/video source.
REFERENCE_PAGE = 'project/bkl046-conoscenza-decam-mgc-20261210/index.html'
REFERENCE_URL = 'https://www.youtube.com/watch?v=BHE3J069NCo'


class Inventory(HTMLParser):
    def __init__(self):
        super().__init__()
        self.flags = Counter()
        self.references = 0
        self.images = Counter()
        self.script = False

    def handle_starttag(self, tag, attrs):
        self.script = tag == 'script'
        a = dict(attrs)
        if tag in ('video', 'audio', 'iframe', 'embed', 'object', 'track'):
            self.flags[tag] += 1
        if tag in ('source', 'link') and (a.get('type') or '').startswith(('video/', 'audio/')):
            self.flags['media type'] += 1
        for key in ('href', 'src', 'data', 'data-src'):
            if a.get(key) and candidate(a[key].strip()):
                if tag == 'a' and key == 'href' and a[key] == REFERENCE_URL:
                    self.references += 1
                else:
                    self.flags['media URL'] += 1
        for name in ('data-dsg-camera-image', 'data-dsg-allsky-image'):
            if tag == 'img' and name in a:
                self.images[name] += 1
                if not (a.get('alt') or '').strip():
                    self.flags['missing alternative'] += 1

    def handle_endtag(self, tag):
        if tag == 'script':
            self.script = False

    def handle_data(self, data):
        if self.script and API.search(data):
            self.flags['inline API'] += 1


def scan(html):
    parser = Inventory()
    parser.feed(html)
    parser.close()
    return parser


def review(name, page):
    flags = page.flags.copy()
    if page.references and (name != REFERENCE_PAGE or page.references != 1):
        flags['unreviewed reference'] = page.references
    return flags


def main(root):
    link = f'<a href="{REFERENCE_URL}">Dimostrazione PixInsight</a>'
    if review(REFERENCE_PAGE, scan(link)) or not review('elsewhere.html', scan(link)):
        raise ValueError('external reference scope')
    for invalid in [link * 2, link + '<audio>', link.replace('NCo', 'NCx'),
                    f'<iframe src="{REFERENCE_URL}">', f'<img src="{REFERENCE_URL}">']:
        if not review(REFERENCE_PAGE, scan(invalid)):
            raise ValueError(invalid)
    for fixture in ['<video muted>', '<audio autoplay>', '<iframe>', '<embed>', '<object>',
                    '<track>', '<source type="audio/ogg">', '<a href="x%2Emp4?q=1">',
                    '<img src="live.mjpg">', '<a href="https://youtu.be/id">',
                    '<script>new Audio("a")</script>', '<img data-dsg-camera-image>']:
        if not scan(fixture).flags:
            raise ValueError(fixture)
    if scan('<pre>&lt;video&gt;</pre><img src="a.jpg">').flags:
        raise ValueError('false positive')
    images, findings, libraries, references = {}, {}, [], {}
    counts = Counter()
    for path in sorted(root.rglob('*')):
        if not path.is_file():
            continue
        name = path.relative_to(root).as_posix()
        ext = path.suffix.lower()
        if ext == '.html':
            counts['html'] += 1
            page = scan(path.read_text(encoding='utf-8-sig'))
            if page.references:
                references[name] = page.references
            flags = review(name, page)
            if flags:
                findings[name] = flags
            if page.images:
                images[name] = page.images
        elif ext in ('.js', '.mjs'):
            counts['scripts'] += 1
            if API.search(path.read_text(encoding='utf-8-sig')):
                if name in ('assets/vendor/three-0.180.0/three.module.min.js',
                            'assets/vendor/three-0.180.0/three.core.min.js'):
                    libraries.append(name)
                else:
                    findings[name] = 'media API'
        elif MEDIA.search(name):
            findings[name] = 'media file'
        elif ext in ('.png', '.webp'):
            counts['pngWebp'] += 1
            if (b'acTL' if ext == '.png' else b'ANIM') in path.read_bytes():
                findings[name] = 'possible animation'
    print(json.dumps(dict(counts=counts, dynamicImages=images, vendorApiCandidates=libraries,
                          externalReferences=references, review=findings), indent=2, sort_keys=True))
    expected = {p: {'data-dsg-allsky-image': 1} for p in ('index.html', 'allsky/index.html', 'status/index.html')}
    expected['status/index.html']['data-dsg-camera-image'] = 1
    if findings or images != expected or not counts['scripts'] or not (root / 'index.html').is_file():
        raise SystemExit('Review media inventory and applicability before publishing')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
