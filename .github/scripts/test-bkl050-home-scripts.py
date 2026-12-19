"""Guard the homepage-only script reduction and fallback cases."""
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
sizes = [(site / "javascripts" / name).read_bytes() for name in names]
print(len(sizes), "home scripts omitted", sum(map(len, sizes)), "bytes",
      sum(len(gzip.compress(data, compresslevel=6)) for data in sizes), "gzip bytes")
if len(sys.argv) > 2:
    before = Path(sys.argv[2])
    original = (before / "index.html").read_text(encoding="utf8")
    assert original != home and slim(original, "index.md", []) == home
    pages = {f.relative_to(site) for f in site.rglob("*.html")}
    assert pages == {f.relative_to(before) for f in before.rglob("*.html")}
    for rel in pages - {Path("index.html")}:
        assert (site / rel).read_bytes() == (before / rel).read_bytes(), rel
    print(len(pages) - 1, "other HTML documents unchanged")
