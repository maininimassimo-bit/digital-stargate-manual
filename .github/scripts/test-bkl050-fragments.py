"""Regression cases for the offline BKL-050 fragment inventory."""
import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

module = runpy.run_path(str(Path(__file__).with_name("verify-published-site.py")))
def audit(site):
    pages = {}
    for path in site.rglob("*.html"):
        parser = module["ReferenceParser"]()
        parser.feed(path.read_text(encoding="utf-8"))
        parser.close()
        pages[path.relative_to(site).as_posix()] = parser
    return module["fragment_report"](pages, "https://maininimassimo-bit.github.io/digital-stargate-manual/")

with tempfile.TemporaryDirectory() as work:
    site = Path(work)
    (site / "guide").mkdir()
    (site / "guide/index.html").write_text("""
        <h1 id="città">A</h1><a name="legacy"></a><p id="a+b">B</p>
        <span id="twice"></span><span id="twice"></span>
        <a href="#citt%C3%A0">A</a><a href="#legacy">L</a><a href="#a+b">B</a>
        <a href="#twice">D</a><a href="#top">T</a><a href="https://example.org/#remote">E</a>
        <a href="../#home">Home</a><a href="#only-script">S</a>
        <script>const text = '<p id="only-script">';</script>
        """, encoding="utf-8")
    (site / "index.html").write_text("""
        <p id="home"></p><a href="guide/?q=test#legacy">A</a>
        <a href="guide/#Legacy">B</a><a href="guide/#Legacy">C</a>
        <a href="manual.pdf#page=2">PDF</a>
        <a href="/digital-stargate-manual/guide/#legacy:~:text=x">D</a>
        """, encoding="utf-8")
    result = audit(site)
    assert result["pages"] == 2
    assert result["counts"] == {"resolved":6,"missing":3,"ambiguous":1,"outside_html_inventory":1}, result
    assert len(result["issues"]) == 4
    # A broken fragment must fail the opt-in check even though the page itself exists.
    (site / "sitemap.xml").write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url/></urlset>')
    (site / "manual.pdf").touch()
    report = site / "fragments.json"
    command = [sys.executable, module["__file__"], "--site", str(site), "--base-path", "/digital-stargate-manual/"]
    ordinary = subprocess.run(command, capture_output=True)
    assert ordinary.returncode == 0, ordinary
    checked = subprocess.run(command + ["--fragment-report", str(report)], capture_output=True)
    assert checked.returncode == 1, checked
    assert json.loads(report.read_text(encoding="utf-8")) == result
    assert b"missing guide/index.html#Legacy" in checked.stdout
    assert b"ambiguous guide/index.html#twice" in checked.stdout
    print("PASS: relative paths, case, UTF-8, plus, legacy anchors, text fragments, duplicate and missing targets")

    # Same Pages project, including network-path references and explicit default port.
    origin = "maininimassimo-bit.github.io"
    project = "/digital-stargate-manual/"
    with (site / "index.html").open("a", encoding="utf-8") as output:
        for url in [f"https://{origin}{project}guide/?q=1#legacy", f"//{origin}{project}manual.pdf",
                    f"https://{origin.upper()}:443{project}guide/#Legacy",
                    f"https://{origin}/digital-stargate-manual-extra/absent",
                    f"https://{origin}.example.org{project}absent", f"https://{origin}:8443{project}absent"]:
            output.write(f'<a href="{url}">Test</a>')
    assert subprocess.run(command, capture_output=True).returncode == 0
    assert audit(site)["counts"]["missing"] == 4
    with (site / "index.html").open("a", encoding="utf-8") as output:
        output.write(f'<a href="https://{origin}{project}absent/#title">Missing</a>')
        output.write(f'<img src="//{origin}{project}lost.png">')
        output.write(f'<area href="https://{origin.upper()}:443{project}gap/">')
    broken = subprocess.run(command, capture_output=True)
    assert broken.returncode == 1 and all(token in broken.stdout for token in
        (b"absent/#title", b"lost.png", b"gap/")), broken
    print("PASS: missing absolute page, network-path image and image map in the same project")
