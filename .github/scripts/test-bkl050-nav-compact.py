"""Primary menu compaction must not rewrite content or fallback markup."""
from pathlib import Path
import sys
import re
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2] / 'hooks'))
from portal_navigation import compact_primary_navigation as compact


class Navigation(unittest.TestCase):
    primary = '<div class="md-sidebar md-sidebar--primary" hidden>'
    secondary = '<div class="md-sidebar md-sidebar--secondary">\n  <nav>TOC</nav></div>'

    def test_padding_only(self):
        item = '<a title="A  B" href="abc/?q=1&amp;x=2">Two  words</a>'
        before = self.primary + '\n    ' + item + '\n  \n  </div>' + self.secondary
        after = self.primary + ' ' + item + ' </div>' + self.secondary
        self.assertEqual(compact(before), after)
        self.assertEqual(compact(after), after)

    def test_unknown_boundaries_or_sensitive_content(self):
        for body in ['<pre>\n  </pre>', '<script>\n  </script>', '<textarea>\n  </textarea>',
                     '<code>\n </code>', '<svg>\n </svg>', '<span style="white-space:pre">\n </span>']:
            page = self.primary + '\n  ' + body + '</div>' + self.secondary
            self.assertEqual(compact(page), page)
        for page in [self.primary + '\n  </div>', self.secondary, '']:
            self.assertEqual(compact(page), page)


if __name__ == '__main__':
    if len(sys.argv) == 2:
        site = Path(sys.argv.pop())
        for route in ['index.html','status/index.html','analytics/index.html','roadmap/index.html']:
            source = (site / route).read_text(encoding='utf-8')
            primary = source.split('<div class="md-sidebar md-sidebar--primary"',1)[1].split('<div class="md-sidebar md-sidebar--secondary"',1)[0]
            assert '<nav ' in primary and 'href=' in primary and not re.search(r'>\s*\n\s*<',primary), route
    unittest.main()
