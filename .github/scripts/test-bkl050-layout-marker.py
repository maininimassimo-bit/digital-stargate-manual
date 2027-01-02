from pathlib import Path
import sys
import re
from collections import Counter

def check(site, reference=None):
    counts = Counter()
    files = {path.relative_to(site) for path in site.rglob('*.html')}
    if reference:
        assert files == {path.relative_to(reference) for path in reference.rglob('*.html')}
    for name in sorted(files):
        html = (site / name).read_bytes()
        wrapper = b'<div class="dsg-immersive-page"' in html
        bodies = re.findall(rb'<body\b[^>]*>', html)
        marked = [tag for tag in bodies if re.search(rb'\sdata-dsg-immersive-layout(?=[\s=>])', tag)]
        assert len(marked) == int(wrapper), name
        assert all(tag.count(b'data-dsg-immersive-layout') == 1 for tag in marked), name
        if wrapper:
            assert len(bodies) == 1 and b'immersive-portal.css?v=' in html, name
        counts['marked' if wrapper else 'other'] += 1
        if reference:
            before = (reference / name).read_bytes()
            normalized = html.replace(b'<body data-dsg-immersive-layout ', b'<body ', 1)
            normalized = normalized.replace(b'immersive-portal.css?v=layout-20270102',
                                            b'immersive-portal.css?v=planner-scale-20270101')
            assert normalized == before, name
    assert counts['marked'] and counts['other']
    assert b'data-dsg-immersive-layout' not in (site/'404.html').read_bytes().split(b'<body',1)[1].split(b'>',1)[0]
    print(dict(counts))

if __name__ == '__main__':
    check(*(Path(arg) for arg in sys.argv[1:]))
