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


def verify_leaves(nav, new_nav):
    """Compare every byte except explicitly allowed padding on plain menu leaves."""
    opener = b'<li class="md-nav__item">'
    old, new = nav.split(opener), new_nav.split(opener)
    assert len(old) == len(new) and old[0] == new[0]
    changed = 0
    for original, candidate in zip(old[1:], new[1:]):
        if original == candidate:
            continue
        anchor, label_start, rest = original.partition(b' <span class="md-ellipsis">')
        assert anchor.startswith(b' <a href="') and anchor.endswith(b'" class="md-nav__link">')
        label, close, tail = rest.partition(b'</span> </a> </li>')
        assert label_start and close and b'<' not in label
        title = label.strip(b' \t\r\n')
        assert title and b'\n' not in title
        assert candidate == (anchor[1:] + label_start[1:] + b' ' + title +
                             b' </span></a></li>' + tail)
        changed += 1
    assert changed
    return changed


def compare(original, candidate, leaves=False):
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
        if leaves:
            result['leaves'] = result.get('leaves', 0) + verify_leaves(nav, new_nav)
        else:
            assert SEPARATOR.sub(b'> <', nav) == SEPARATOR.sub(b'> <', new_nav), path
        result['changed'] += 1
        if path.as_posix() in ('index.html','status/index.html','analytics/index.html','roadmap/index.html'):
            result['samples'][path.as_posix()] = [
                dict(html=len(data),gzip6=len(gzip.compress(data, compresslevel=6, mtime=0)))
                for data in (a,b)]
    assert result['changed'] and len(result['samples']) == 4
    return result


if __name__ == '__main__':
    if not __debug__ or sys.argv[3:] not in ([], ['--leaves']):
        raise ValueError('Run with assertions enabled and two builds, optionally --leaves')
    print(json.dumps(compare(Path(sys.argv[1]), Path(sys.argv[2]), bool(sys.argv[3:])), indent=2))
