#!/usr/bin/env python3
"""Validate internal links/assets and sitemap in a built MkDocs site."""
from __future__ import annotations

import argparse
import gzip
import zlib
import json
from collections import Counter
from urllib.parse import unquote, urljoin, urlsplit
import html.parser
import sys
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

PAGES_HOST = "maininimassimo-bit.github.io"


class ReferenceParser(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.targets = Counter()
        self.links = []
        self.canonicals = []
        self.in_head = False
        self.base = None
        self.references: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "head":
            self.in_head = True
        elif tag == "body":
            self.in_head = False
        values = dict(attrs)
        if tag == "base" and self.base is None:
            self.base = values.get("href")
        for value in {values.get("id"), values.get("name") if tag == "a" else None}:
            if value:
                self.targets[value] += 1
        href = values.get("href")
        if tag == "link" and "canonical" in (values.get("rel") or "").lower().split():
            self.canonicals.append(href if self.in_head else None)
        if tag in {"a", "area"} and href and "#" in href:
            self.links.append(href)
        if tag in {"a", "area", "link"} and values.get("href"):
            self.references.append((tag, values["href"] or ""))
        if tag in {"script", "img", "iframe", "source"} and values.get("src"):
            self.references.append((tag, values["src"] or ""))

    def handle_endtag(self, tag: str) -> None:
        if tag == "head":
            self.in_head = False


def normalize_base_path(value: str) -> str:
    if not value or value == "/":
        return "/"
    return f"/{value.strip('/')}/"


def resolve(site: Path, page: Path, reference: str, base_path: str) -> Path | None:
    parsed = urllib.parse.urlsplit(reference)
    if parsed.scheme and parsed.scheme not in {"http", "https"}:
        return None
    raw = urllib.parse.unquote(parsed.path)
    if parsed.netloc or parsed.scheme:
        default_port = "80" if parsed.scheme == "http" else "443"
        if parsed.netloc.lower() not in {PAGES_HOST, f"{PAGES_HOST}:{default_port}"}:
            return None
        # The same GitHub Pages host can serve other repositories.
        prefix = normalize_base_path(base_path)
        if raw != prefix.rstrip("/") and not raw.startswith(prefix):
            return None
    if not raw:
        return None

    if raw.startswith("/"):
        normalized_base = normalize_base_path(base_path)
        if normalized_base != "/":
            base_without_trailing = normalized_base.rstrip("/")
            if raw == base_without_trailing or raw == normalized_base:
                raw = "/"
            elif raw.startswith(normalized_base):
                raw = "/" + raw[len(normalized_base):]
        target = site / raw.lstrip("/")
    else:
        target = page.parent / raw

    target = target.resolve()
    try:
        target.relative_to(site.resolve())
    except ValueError:
        return target
    if target.is_dir():
        target = target / "index.html"
    elif not target.exists() and target.suffix == "":
        directory_index = target / "index.html"
        html_file = target.with_suffix(".html")
        if directory_index.exists():
            target = directory_index
        elif html_file.exists():
            target = html_file
    return target


def validate_sitemap(site: Path) -> list[str]:
    sitemap = site / "sitemap.xml"
    compressed = site / "sitemap.xml.gz"
    if sitemap.exists():
        payload = sitemap.read_bytes()
    elif compressed.exists():
        with gzip.open(compressed, "rb") as handle:
            payload = handle.read()
    else:
        return ["sitemap.xml(.gz) missing"]
    try:
        root = ET.fromstring(payload)
    except ET.ParseError as exc:
        return [f"sitemap parse error: {exc}"]
    urls = root.findall("{http://www.sitemaps.org/schemas/sitemap/0.9}url")
    if not urls:
        return ["sitemap contains zero URLs"]
    return []


# Independent HTML artifacts and error pages have no MkDocs canonical.
OUTSIDE_SITEMAP = {
    "404.html",
    "analytics/dashboard.html",
    "scientific-transients-lab/index.html",
    "operations/lte-manciano-2026-12-17/FA-demo.html",
    "operations/lte-manciano-2026-12-17/Mappa-BTS-Manciano.html",
}


def sitemap_report(site, pages, base_url):
    """Match both sitemap inventories to canonical URLs without HTTP requests."""
    issues = []
    expected = set()
    excluded = []
    for name, page in sorted(pages.items()):
        if name in OUTSIDE_SITEMAP and not page.canonicals:
            excluded.append(name)
            continue
        path = name[:-10] if name == "index.html" or name.endswith("/index.html") else name
        url = base_url + urllib.parse.quote(path, safe="/-._~")
        if page.canonicals != [url]:
            issues.append(f"{name}: expected one canonical {url}, got {page.canonicals!r}")
        expected.add(url)

    namespace = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    counts = {}
    lastmod = {}
    for filename in ("sitemap.xml", "sitemap.xml.gz"):
        try:
            payload = (site / filename).read_bytes()
            if filename.endswith(".gz"):
                payload = gzip.decompress(payload)
            root = ET.fromstring(payload)
        except (OSError, EOFError, ET.ParseError, zlib.error) as error:
            issues.append(f"{filename}: {error}")
            continue
        if root.tag != namespace + "urlset":
            issues.append(f"{filename}: expected urlset")
        # Portal policy: do not advertise a build timestamp as a content change.
        lastmod[filename] = len(root.findall(".//" + namespace + "lastmod"))
        if lastmod[filename]:
            issues.append(f"{filename}: {lastmod[filename]} unverified lastmod values")
        urls = Counter()
        for index, entry in enumerate(root.findall(namespace + "url"), 1):
            locations = entry.findall(namespace + "loc")
            if len(locations) != 1 or not locations[0].text or len(locations[0]):
                issues.append(f"{filename}: invalid loc at entry {index}")
                continue
            urls[locations[0].text] += 1
        counts[filename] = len(urls)
        for url in sorted(expected - urls.keys()):
            issues.append(f"{filename}: missing {url}")
        for url in sorted(urls.keys() - expected):
            issues.append(f"{filename}: unexpected {url}")
        for url, count in urls.items():
            if count > 1:
                issues.append(f"{filename}: duplicate {url}")
    if not expected:
        issues.append("No canonical pages to verify")
    return dict(pages=len(pages), expected=len(expected), excluded=excluded,
                unique=counts, lastmod=lastmod, issues=issues)


# The archived LTE transcriptions explicitly declare search.exclude in front matter.
SEARCH_EXCLUSIONS = {
    f"operations/lte-manciano-2026-12-17/{slug}/"
    for slug in ("audit-v11", "relazione-v10", "riepilogo-v10")
}


def search_report(pages, index):
    """Match Material search locations against the same HTML parsed for fragments."""
    inventory = {name.removesuffix("index.html") if name == "index.html" or name.endswith("/index.html")
                 else name: page for name, page in pages.items() if page.canonicals}
    issues = []
    docs = index.get("docs") if isinstance(index, dict) else None
    if not isinstance(docs, list) or not docs:
        docs = []
        issues.append("Missing or empty search docs")
    roots = set()
    seen = set()
    sections = 0
    for number, item in enumerate(docs, 1):
        if not isinstance(item, dict) or not isinstance(item.get("location"), str):
            issues.append(f"Invalid search location at entry {number}")
            continue
        location = item["location"]
        if not isinstance(item.get("title"), str) or not item["title"].strip():
            issues.append(f"Empty search title at entry {number}")
        path, marker, fragment = location.partition("#")
        anchor = unquote(fragment)
        key = (path, anchor)
        if key in seen:
            issues.append(f"Duplicate search result: {location!r}")
        seen.add(key)
        if path not in inventory or path in SEARCH_EXCLUSIONS:
            issues.append(f"Unexpected search destination: {location!r}")
        elif marker:
            if not anchor or inventory[path].targets[anchor] != 1:
                issues.append(f"Missing or ambiguous search fragment: {location!r}")
            else:
                sections += 1
        else:
            roots.add(path)
    for path in sorted(inventory.keys() - SEARCH_EXCLUSIONS - roots):
        issues.append(f"Missing search page: {path!r}")
    return dict(entries=len(docs), pages=len(roots), sections=sections,
                excluded=sorted(inventory.keys() & SEARCH_EXCLUSIONS), issues=issues)


def fragment_report(pages, base_url):
    """Check links in the HTML inventory without fetching remote resources."""
    targets = {}
    links = Counter()
    project = urlsplit(base_url)
    for source, page in pages.items():
        targets[source] = page.targets
        base = urljoin(base_url + source, page.base or "")
        for href in page.links:
            absolute = urljoin(base, href)
            url = urlsplit(absolute)
            if (url.scheme != project.scheme or not url.path.startswith(project.path)
                    or url.netloc.lower() not in {project.netloc, project.netloc + ":443"}):
                continue
            anchor = unquote(url.fragment.split(":~:", 1)[0])
            if not anchor or anchor.lower() == "top":
                continue
            name = unquote(url.path[len(project.path):])
            links[source, name, anchor] += 1
    issues = []
    counts = Counter()
    for (source, name, anchor), occurrences in sorted(links.items()):
        destination = name + "index.html" if not name or name.endswith("/") else name
        if destination not in targets and "." not in destination.split("/")[-1]:
            destination += "/index.html"
        if destination not in targets:
            state = "outside_html_inventory"
        else:
            matches = targets[destination][anchor]
            state = "missing" if not matches else "ambiguous" if matches > 1 else "resolved"
        counts[state] += occurrences
        if state != "resolved":
            issues.append(dict(source=source, destination=destination, anchor=anchor,
                               state=state, occurrences=occurrences))
    return dict(pages=len(targets), counts=dict(counts), issues=issues)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", default="site")
    parser.add_argument(
        "--base-path",
        default="/",
        help="Published URL base path, for example /digital-stargate-manual/.",
    )
    parser.add_argument("--fragment-report", type=Path, help="Check static HTML fragments and save JSON")
    parser.add_argument("--sitemap-report", type=Path, help="Compare Pages canonicals and both sitemaps")
    parser.add_argument("--search-report", type=Path, help="Check Material search destinations")
    args = parser.parse_args()
    pages = {}
    site = Path(args.site).resolve()
    failures: list[str] = []
    for page in sorted(site.rglob("*.html")):
        parser_html = ReferenceParser()
        parser_html.feed(page.read_text(encoding="utf-8", errors="replace"))
        parser_html.close()
        if args.fragment_report or args.sitemap_report or args.search_report:
            pages[page.relative_to(site).as_posix()] = parser_html
        for tag, reference in parser_html.references:
            target = resolve(site, page, reference, args.base_path)
            if target is not None and not target.exists():
                failures.append(f"{page.relative_to(site)}: <{tag}> {reference} -> missing {target}")
        if args.fragment_report or args.sitemap_report or args.search_report:
            parser_html.references.clear()
    if args.fragment_report:
        report = fragment_report(pages, f"https://{PAGES_HOST}" + normalize_base_path(args.base_path))
        args.fragment_report.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print("Static fragments:", report["pages"], report["counts"])
        if not pages or not report["counts"].get("resolved"):
            failures.append("No static HTML fragment coverage")
        for issue in report["issues"]:
            if issue["state"] in {"missing", "ambiguous"}:
                failures.append(f'{issue["source"]}: {issue["state"]} {issue["destination"]}#{issue["anchor"]}')
    if args.search_report:
        index = json.loads((site / "search/search_index.json").read_bytes())
        report = search_report(pages, index)
        args.search_report.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print("Search coverage:", report["pages"], "pages and", report["sections"], "sections")
        failures.extend(report["issues"])
    if args.sitemap_report:
        report = sitemap_report(site, pages, f"https://{PAGES_HOST}" + normalize_base_path(args.base_path))
        args.sitemap_report.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print("Sitemap coverage:", report["expected"], report["unique"])
        failures.extend(report["issues"])
    else:
        failures.extend(validate_sitemap(site))
    if failures:
        print("Published-site integrity validation failed:")
        for failure in failures:
            print(f" - {failure}")
        return 1
    html_count = sum(1 for _ in site.rglob("*.html"))
    print(f"Published-site integrity OK: {html_count} HTML pages, internal references resolved, sitemap populated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
