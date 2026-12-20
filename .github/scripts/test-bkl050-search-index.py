"""Regression cases for Material search coverage and fragment resolution."""
import runpy
import unittest
from pathlib import Path

module = runpy.run_path(str(Path(__file__).with_name("verify-published-site.py")))
audit = module["search_report"]


def page(body=""):
    parser = module["ReferenceParser"]()
    parser.feed('<head><link rel="canonical" href="https://example.org/"></head><body>'+body+'</body>')
    parser.close()
    return parser


class Search(unittest.TestCase):
    def setUp(self):
        self.excluded = sorted(module["SEARCH_EXCLUSIONS"])[0]
        self.pages = {"index.html": page(), "a/index.html": page('<h2 id="a+b">A</h2>'),
                      self.excluded+"index.html": page()}
        self.docs = [{"title": "Title", "location": path} for path in ("", "a/", "a/#a%2Bb")]

    def test_inventory(self):
        report = audit(self.pages, {"docs": self.docs})
        self.assertEqual(report, dict(entries=3, pages=2, sections=1, excluded=[self.excluded], issues=[]))

    def test_invalid_entries(self):
        for entry in [None, {}, {"location": 0}, {"title": " ", "location": "a/#a+b"}]:
            with self.subTest(entry=entry):
                self.assertTrue(audit(self.pages, {"docs": self.docs[:2]+[entry]})["issues"])
        for index in [None, {}, {"docs": []}, {"docs": "invalid"}, {"docs": self.docs[1:]}]:
            self.assertTrue(audit(self.pages, index)["issues"])

    def test_unexpected_and_duplicate(self):
        for location in ("a/", "a/#a+b", "a/#", "a/#unknown", self.excluded, "https://example.org/", "b/"):
            with self.subTest(location=location):
                docs = self.docs+[dict(location=location, title="Extra")]
                self.assertTrue(audit(self.pages, {"docs": docs})["issues"])

    def test_ambiguous(self):
        self.pages["a/index.html"] = page('<h2 id="a+b">A</h2><a name="a+b"></a>')
        self.assertTrue(audit(self.pages, {"docs": self.docs})["issues"])

    def test_section_does_not_replace_root(self):
        report = audit(self.pages, {"docs": self.docs[::2]})
        self.assertEqual(report["issues"], ["Missing search page: 'a/'"])


if __name__ == "__main__":
    unittest.main()
