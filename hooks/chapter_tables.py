"""Provide keyboard scrolling for wide Markdown tables in documentation pages."""
import re

TABLE = re.compile(r'<table>\s*<thead>(.*?)</thead>.*?</table>', re.S)
COLUMN = re.compile(r'<th(?=[ >])')


def on_page_content(html, *, page, **kwargs):
    if not page.file.src_uri.startswith((
        'chapters/', 'architecture/', 'appendices/', 'developer/', 'operations/',
        'project/', 'releases/', 'ui/', 'analytics/',
    )):
        return html
    number = 0

    def wrap(match):
        nonlocal number
        number += 1
        # The theme reserves five rem per column. Up to three fit at 320px.
        if len(COLUMN.findall(match[1])) < 4:
            return match[0]
        return ('<div data-static-scroll role="group" tabindex="0" '
                f'aria-label="Tabella {number}. Scorri con le frecce sinistra e destra">'
                + match[0] + '</div>')

    return TABLE.sub(wrap, html)
