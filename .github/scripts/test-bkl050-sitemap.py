"""Adversarial fixtures for the offline Pages sitemap comparison."""
import gzip
import runpy
import tempfile
import unittest
from pathlib import Path

module = runpy.run_path(str(Path(__file__).with_name("verify-published-site.py")))
BASE = "https://maininimassimo-bit.github.io/digital-stargate-manual/"


def page(*urls):
    parser = module["ReferenceParser"]()
    parser.feed("<head>" + "".join(f'<link rel="Canonical" href="{url}">' for url in urls) + "</head>")
    parser.close()
    return parser


def xml(*urls):
    rows = "".join(f"<url><loc>{url}</loc></url>" for url in urls)
    return f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{rows}</urlset>'.encode()


class Sitemap(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.site = Path(tmp.name)
        self.pages = {"index.html": page(BASE), "a/index.html": page(BASE+"a/"), "404.html": page()}
        self.valid = xml(BASE, BASE+"a/")
        self.plain = self.site / "sitemap.xml"
        self.gz = self.site / "sitemap.xml.gz"
        self.plain.write_bytes(self.valid)
        self.gz.write_bytes(gzip.compress(self.valid))

    def issues(self):
        return module["sitemap_report"](self.site, self.pages, BASE)["issues"]

    def test_inventory(self):
        self.assertEqual(self.issues(), [])
        self.pages["new.html"] = page()
        self.assertTrue(self.issues())

    def test_canonical(self):
        for urls in [(), (BASE,), (BASE+"a/", BASE+"a/"), ("a/",)]:
            with self.subTest(urls=urls):
                self.pages["a/index.html"] = page(*urls)
                self.assertTrue(self.issues())

    def test_body_link_does_not_replace_head(self):
        item = page()
        item.feed(f'<body><link rel="canonical" href="{BASE}"></body>')
        self.pages["index.html"] = item
        self.assertTrue(self.issues())

    def test_bad_locations(self):
        for payload in [xml(BASE), xml(BASE, BASE+"a/", BASE), xml(BASE, BASE+"404.html", BASE+"a/"),
                        xml(BASE, "https://example.org/a/"), self.valid.replace(b"</loc>", b"</loc><loc/>"),
                        b"<urlset>", self.valid.replace(b"urlset", b"wrong")]:
            with self.subTest(payload=payload):
                self.plain.write_bytes(payload)
                self.assertTrue(self.issues())

    def test_unverified_build_dates(self):
        dated = self.valid.replace(b"</url>", b"<lastmod>2026-12-20</lastmod></url>")
        self.plain.write_bytes(dated)
        self.assertEqual(self.issues(), ["sitemap.xml: 2 unverified lastmod values"])
        self.plain.write_bytes(self.valid)
        self.gz.write_bytes(gzip.compress(dated))
        self.assertEqual(self.issues(), ["sitemap.xml.gz: 2 unverified lastmod values"])

    def test_gzip(self):
        for data in [b"invalid", gzip.compress(xml(BASE)), gzip.compress(self.valid)[:-4]]:
            self.gz.write_bytes(data)
            self.assertTrue(self.issues())
        self.gz.unlink()
        self.assertTrue(self.issues())


if __name__ == "__main__":
    unittest.main()
