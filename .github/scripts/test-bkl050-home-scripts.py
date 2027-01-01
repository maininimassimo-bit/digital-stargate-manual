"""Guard the homepage and section script reduction and fallback cases."""
from pathlib import Path
import gzip
import re
import runpy
import sys

hook = runpy.run_path(str(Path(__file__).resolve().parents[2] / "hooks/portal_navigation.py"))
names = hook["_SCIENCE_SCRIPTS"]
slim = hook["slim_home"]
site = Path(sys.argv[1])
home = (site / "index.html").read_text(encoding="utf8")
preload = hook['preload_section_scripts']
scripts = re.findall(r'<script src="([^"]+)"></script>', home)
hints = re.findall(r'<link rel="preload" as="script" href="([^"]+)">', home)
assert scripts == hints and len(set(hints)) == 9
plain = re.sub(r'<link rel="preload" as="script" href="[^"]+">', '', home)
assert preload(plain, "index.md") == home
for altered in [home, plain.replace(scripts[1], scripts[2]),
                plain.replace(scripts[1], '../' + scripts[1]),
                plain.replace(scripts[1], 'https://example.invalid/a.js'),
                plain.replace('<script src=', '<script defer src=', 1),
                plain.replace('<script src="javascripts/', '<div></div><script src="javascripts/', 1)]:
    assert preload(altered, "index.md") == altered
assert preload(plain, "other.md") == plain
assert len(names) == 23 and not any("javascripts/" + name in home for name in names)
assert "data-dsg-home-snapshot" in home
for route in ("pixinsight-pilot", "scientific-image-gallery", "scientific-transient-analysis"):
    page = (site / route / "index.html").read_text(encoding="utf8")
    ordered = re.findall(r'<script src="[^"]*javascripts/([^"?]+)"></script>', page)
    assert [name for name in ordered if name in names] == list(names), route
tags = [f'<script src="javascripts/{name}"></script>' for name in names]
fixture = '<main data-dsg-home-snapshot></main>' + '\n'.join(tags)
assert slim(fixture, "index.md", []) == '<main data-dsg-home-snapshot></main>'
assert slim(fixture, "other/index.md", []) == fixture
assert slim(fixture, "index.md", ["navigation.instant"]) == fixture
for marker in ("data-piai-science", "data-dsg-transients", "data-session-photo-gallery",
               "data-dsg-case-workspace", "data-bkl049-workflows"):
    page = f'<div {marker}></div>' + fixture
    assert slim(page, "index.md", []) == page
for page in (fixture + tags[0], fixture.replace(tags[1], ""), fixture.replace(" src=", " defer src=")):
    assert slim(page, "index.md", []) == page
styles = hook['_SECTION_STYLES']
for name, markers in styles.items():
    link = f'<link rel="stylesheet" href="styles/{name}.css">'
    assert link not in home, name
    assert link not in slim(link + fixture, 'index.md', [])
    for marker in markers:
        page = link + fixture + f'<div class="{marker}"></div>'
        assert link in slim(page, 'index.md', [])
    for route in ('analytics', 'status', 'roadmap', 'scientific-image-gallery'):
        assert f'href="../styles/{name}.css"' in (site / route / 'index.html').read_text(encoding="utf8")
section = hook["_SECTION_SCRIPTS"]
section_tags = [f'<script src="javascripts/{name}"></script>' for name in section]
assert len(section) == 7
assert not any('javascripts/' + name.split('?')[0] in home for name in section)
for route in ('status', 'roadmap'):
    page = (site / route / 'index.html').read_text(encoding="utf8")
    assert all(f'src="../javascripts/{name}"' in page for name in section), route
full = fixture + ''.join(section_tags)
assert slim(full, 'index.md', []) == '<main data-dsg-home-snapshot></main>'
assert slim(full, 'index.md', ['navigation.instant']) == full
assert slim(full, 'status/index.md', []) == full
for marker in hook['_SECTION_MARKERS']:
    marked = full + f'<div {marker}></div>'
    assert slim(marked, 'index.md', []) == marked
for altered in (section_tags[::-1], section_tags[:-1], section_tags + section_tags[:1],
                [section_tags[0].replace(' src=', ' defer src='), *section_tags[1:]]):
    suffix = ''.join(altered)
    assert slim(fixture + suffix, 'index.md', []).endswith(suffix)
extra = [(site / "javascripts" / name.split('?')[0]).read_bytes() for name in section]
print(len(extra), "section scripts omitted", sum(map(len, extra)), "bytes",
      sum(len(gzip.compress(data, compresslevel=6)) for data in extra), "gzip bytes")
sizes = [(site / "javascripts" / name).read_bytes() for name in names]
print(len(sizes), "home scripts omitted", sum(map(len, sizes)), "bytes",
      sum(len(gzip.compress(data, compresslevel=6)) for data in sizes), "gzip bytes")
status = (site / 'status/index.html').read_text(encoding="utf8")
status_scripts = re.findall(r'<script src="([^"]+)"></script>', status)
assert len(status_scripts) == 16 and status_scripts == re.findall(
    r'<link rel="preload" as="script" href="([^"]+)">', status)
assert not any("javascripts/" + name in status for name in names)
assert all("../javascripts/" + name in status_scripts for name in section)
strip_hints = lambda text: re.sub(r'<link rel="preload" as="script" href="[^"]+">', '', text)
route = 'status/index.md'
slim_section = hook['slim_section']
group = [f'<script src="../javascripts/{name}"></script>' for name in names]
insert = '<script src="../javascripts/homepage-effects.js'
assert insert in status
candidate = strip_hints(status)
def restore(tags):
    return candidate.replace(insert, '\n'.join(tags) + insert, 1)
original_status = restore(group)
assert slim_section(original_status, route, []) == candidate
assert slim_section(original_status, route, ['navigation.instant']) == original_status
assert slim_section(original_status, 'other/index.md', []) == original_status
for altered in [restore(group[::-1]), restore(group[:-1]), restore(group + group[:1]),
                restore([group[0].replace(' src=', ' defer src='), *group[1:]]),
                original_status.replace('data-observatory-status', 'missing-status'),
                original_status + '<div data-photo-upload></div>',
                original_status + '<div data-dsg-transients></div>',
                original_status + '<script src="extra.js"></script>']:
    assert slim_section(altered, route, []) == altered
sections = {Path(source).with_suffix('.html'): marker for source, marker in hook['_SECTION_ROOTS'].items()}
assert len(sections) == 6
for rel, marker in sections.items():
    text = (site / rel).read_text(encoding="utf8")
    src = rel.with_suffix('.md').as_posix()
    urls = re.findall(r'<script src="([^"]+)"></script>', text)
    assert len(urls) == 16 and urls == re.findall(r'<link rel="preload" as="script" href="([^"]+)">', text), src
    assert not any('javascripts/' + name in text for name in names), src
    assert all('../javascripts/' + name in urls for name in section), src
    plain = strip_hints(text)
    restored = plain.replace(insert, '\n'.join(group) + insert, 1)
    assert restored != plain and slim_section(restored, src, []) == plain, src
    assert slim_section(restored, src, ['navigation.instant']) == restored
    for altered in [restored.replace(marker, 'missing'), restored + '<div data-photo-gallery></div>',
                    restored.replace(group[0], ''), restored.replace(group[0], group[0] * 2)]:
        assert slim_section(altered, src, []) == altered, src

if sys.argv[2:3] == ['--before-sections']:
    before = Path(sys.argv[3])
    pages = {f.relative_to(site) for f in site.rglob('*.html')}
    assert pages == {f.relative_to(before) for f in before.rglob('*.html')}
    changed = {rel for rel in pages if (site / rel).read_bytes() != (before / rel).read_bytes()}
    assert changed == set(sections) - {Path('status/index.html')}, changed
    for rel in changed:
        src = rel.with_suffix('.md').as_posix()
        old = (before / rel).read_text(encoding='utf8')
        assert preload(slim_section(strip_hints(old), src, []), src) == (site / rel).read_text(encoding='utf8')
    print(len(changed), 'sections optimized,', len(pages)-len(changed), 'other pages unchanged')
elif len(sys.argv) > 2 and sys.argv[2] != "--before-status":
    before = Path(sys.argv[2])
    original = (before / "index.html").read_text(encoding="utf8")
    expected = slim(original, "index.md", [])
    expected = hook['_without_section_scripts'](expected)
    for name in styles:
        expected = expected.replace(f'<link rel="stylesheet" href="styles/{name}.css">', '')
    expected = preload(expected, "index.md")
    assert original != home and expected == home
    pages = {f.relative_to(site) for f in site.rglob("*.html")}
    assert pages == {f.relative_to(before) for f in before.rglob("*.html")}
    for rel in pages - {Path("index.html")}:
        assert (site / rel).read_bytes() == (before / rel).read_bytes(), rel
    print(len(pages) - 1, "other HTML documents unchanged")

if sys.argv[2:3] == ['--before-status']:
    before = Path(sys.argv[3])
    original = (before / "status/index.html").read_text(encoding="utf8")
    expected = preload(slim_section(strip_hints(original), route, []), route)
    assert original != status and expected == status
    pages = {f.relative_to(site) for f in site.rglob("*.html")}
    assert pages == {f.relative_to(before) for f in before.rglob("*.html")}
    for rel in pages - {Path("status/index.html")}:
        assert (site / rel).read_bytes() == (before / rel).read_bytes(), rel
    print(len(pages) - 1, "other HTML documents unchanged")
