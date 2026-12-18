"""Compare two otherwise identical MkDocs builds. No network or source writes."""
import gzip
import json
from pathlib import Path
import re
import sys

PRIMARY = b'<div class="md-sidebar md-sidebar--primary"'
SECONDARY = b'<div class="md-sidebar md-sidebar--secondary"'
SEPARATOR = re.compile(rb'>[ \r\n\t]+<')


def split_page(data):
    before, marker, rest = data.partition(PRIMARY)
    if not marker:
        return data, b'', b''
    primary, end, after = rest.partition(SECONDARY)
    if not end:
        raise ValueError('Missing secondary navigation boundary')
    return before, marker + primary, end + after


def compare(original, candidate):
    assert not original.samefile(candidate)
    paths = sorted(p.relative_to(original) for p in original.rglob('*.html'))
    assert paths and paths == sorted(p.relative_to(candidate) for p in candidate.rglob('*.html'))
    result = dict(pages=len(paths), changed=0, unchanged=0, before=0, after=0, samples={})
    for path in paths:
        a, b = [(folder / path).read_bytes() for folder in (original, candidate)]
        result['before'] += len(a)
        result['after'] += len(b)
        if a == b:
            result['unchanged'] += 1
            continue
        start, nav, end = split_page(a)
        new_start, new_nav, new_end = split_page(b)
        assert nav and new_nav and len(b) < len(a), path
        assert start == new_start and end == new_end, path
        # Compare every tag, attribute and text label including payloads.
        assert SEPARATOR.sub(b'> <', nav) == SEPARATOR.sub(b'> <', new_nav), path
        result['changed'] += 1
        if path.as_posix() in ('index.html','status/index.html','analytics/index.html','roadmap/index.html'):
            result['samples'][path.as_posix()] = [
                dict(html=len(data),gzip6=len(gzip.compress(data, compresslevel=6, mtime=0)))
                for data in (a,b)]
    assert result['changed'] and len(result['samples']) == 4
    return result


if __name__ == '__main__':
    print(json.dumps(compare(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
