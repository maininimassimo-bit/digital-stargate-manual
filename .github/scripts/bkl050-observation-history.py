"""Reconstruct BKL-050 observations from GitHub Actions logs. Read-only."""
import argparse
import json
import re
import subprocess
from collections import Counter
from datetime import datetime
from pathlib import Path
from statistics import median

ROUTES = ('/', 'status/', 'roadmap/', 'analytics/')
BASE = 'https://maininimassimo-bit.github.io/digital-stargate-manual/'
REPO = 'maininimassimo-bit/digital-stargate-manual'


def gh(*args):
    return subprocess.check_output(['gh', 'run', *args, '--repo', REPO], encoding='utf8')


def extract(log):
    lines = [line.split('Z ', 1)[1] for line in log.splitlines()
             if line.startswith('compare\t') and 'Z ' in line]
    starts = [i for i, line in enumerate(lines) if line.startswith('  "scope": "Public static HTML GET,')]
    if len(starts) != 1 or not starts[0]:
        raise ValueError('Missing or ambiguous report')
    report, _ = json.JSONDecoder().raw_decode('\n'.join(lines[starts[0]-1:]))
    rows = report['rows']
    if tuple(row['route'] for row in rows) != ROUTES:
        raise ValueError('Missing, duplicate or reordered routes')
    for row in rows:
        if type(row['elapsed_ms']) is not int or row['elapsed_ms'] < 0:
            raise ValueError('Invalid duration')
        if not row['sample_at'].endswith('+00:00'):
            raise ValueError('Expected UTC')
        datetime.fromisoformat(row['sample_at'])
        if row['ok'] is not True or row['status'] != 200 or row['final_url'] != BASE + row['route'].lstrip('/'):
            raise ValueError('Failed GET')
        for key in ('html', 'content_marker', 'canonical_match', 'page_match', 'heading', 'complete'):
            if row[key] is not True:
                raise ValueError('Failed identity check: ' + key)
        for key in ('hsts', 'csp_header', 'referrer_header'):
            if type(row[key]) is not bool:
                raise ValueError('Missing header observation')
    return rows


FEEDS = ('data/realtime/latest-observation.json', 'data/scientific-session-catalog.json',
         'data/home-session-summary.json')


def extract_feeds(log, *, include_errors=False):
    prefix = 'BKL050_JSON_GET '
    lines = [line.split('Z ', 1)[1] for line in log.splitlines()
             if line.startswith('compare\t') and 'Z ' in line]
    rows = [json.loads(line[len(prefix):]) for line in lines if line.startswith(prefix)]
    if not all(isinstance(row, dict) for row in rows) or tuple(row.get('path') for row in rows) != FEEDS:
        raise ValueError('Missing, duplicate or reordered JSON observations')
    for row in rows:
        status, outcome = row['status'], row['outcome']
        if status is None:
            allowed = ('request_error',)
        elif type(status) is not int or not 100 <= status <= 599:
            raise ValueError('Invalid HTTP status')
        elif status == 200:
            allowed = ('ok', 'invalid_json', 'invalid_shape')
        else:
            allowed = ('http_error',)
        if outcome not in allowed or (not include_errors and outcome != 'ok'):
            raise ValueError('Unsuccessful or inconsistent JSON GET')
        if type(row['elapsed_ms']) is not int or row['elapsed_ms'] < 0:
            raise ValueError('Invalid JSON duration')
        if not isinstance(row['utc'], str) or not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z', row['utc']):
            raise ValueError('Expected JSON UTC timestamp')
        datetime.fromisoformat(row['utc'].replace('Z', '+00:00'))
    return rows


def summary(rows, *, html=True):
    ordered = sorted(rows, key=lambda r: datetime.fromisoformat(r['sample_at']))
    times = [datetime.fromisoformat(r['sample_at']) for r in ordered]
    ms = sorted(r['elapsed_ms'] for r in ordered)
    if len(set(times)) != len(times):
        raise ValueError('Duplicate observation')
    gaps = [(b-a).total_seconds() for a, b in zip(times, times[1:])]
    i = gaps.index(max(gaps)) if gaps else None
    result = dict(n=len(ms), first=ordered[0]['sample_at'], last=ordered[-1]['sample_at'],
                median_ms=median(ms), p95_ms=ms[(95*len(ms)-1)//100], max_ms=max(ms),
                longest_gap_s=max(gaps, default=None),
                gap_start=ordered[i]['sample_at'] if i is not None else None,
                gap_end=ordered[i+1]['sample_at'] if i is not None else None)
    if html:
        result['headers'] = {k: sum(row[k] for row in ordered) for k in ('hsts','csp_header','referrer_header')}
    return result


def feed_summary(rows):
    successful = [dict(sample_at=r['utc'].replace('Z', '+00:00'), elapsed_ms=r['elapsed_ms'])
                  for r in rows if r['outcome'] == 'ok']
    if len({r['utc'] for r in rows}) != len(rows):
        raise ValueError('Duplicate JSON observation')
    return dict(attempts=len(rows), outcomes=Counter(r['outcome'] for r in rows),
                successful=summary(successful, html=False) if successful else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--created', required=True, help='UTC GitHub creation range')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--feeds', action='store_true', help='Also require three successful JSON GETs per run')
    parser.add_argument('--feed-incidents', action='store_true',
                        help='With --feeds save complete reports including JSON failures, then exit 1')
    args = parser.parse_args()
    if args.feed_incidents and not args.feeds:
        parser.error('--feed-incidents requires --feeds')
    runs = json.loads(gh('list', '-w', 'bkl050-published-consistency.yml', '--created', args.created,
                         '--limit', '1000', '--json', 'databaseId,createdAt,conclusion,event,status,attempt'))
    if not runs or len(runs) >= 1000 or len({r['databaseId'] for r in runs}) != len(runs):
        raise ValueError('Empty, truncated or duplicated run list')
    samples = []
    feeds = []
    for run in sorted(runs, key=lambda r: r['databaseId']):
        if run['status'] != 'completed' or run['attempt'] != 1:
            raise ValueError(f'Inspect incomplete or rerun workflow {run["databaseId"]}')
        if run['conclusion'] == 'skipped':
            continue
        failed = run['conclusion'] == 'failure'
        if run['conclusion'] != 'success' and not (failed and args.feed_incidents):
            raise ValueError(f'Inspect failed workflow {run["databaseId"]}')
        try:
            log = gh('view', str(run['databaseId']), '--log')
            rows = extract(log)
            if args.feeds:
                observations = extract_feeds(log, include_errors=args.feed_incidents)
                if failed != any(r['outcome'] != 'ok' for r in observations):
                    raise ValueError('Workflow and feed outcomes disagree')
                if args.feed_incidents:
                    run['feed_status'] = [r['status'] for r in observations]
                    run['feed_outcome'] = [r['outcome'] for r in observations]
                run['feed_ms'] = [r['elapsed_ms'] for r in observations]
                run['feed_utc'] = [r['utc'] for r in observations]
                feeds.extend(observations)
        except (KeyError, ValueError) as exc:
            raise ValueError(f'Run {run["databaseId"]}: {exc}') from exc
        samples.extend(rows)
        run['ms'] = [r['elapsed_ms'] for r in rows]
        run['utc'] = [r['sample_at'] for r in rows]
    if not samples:
        raise ValueError('No measurements')
    result = dict(created=args.created, scope='Static GET after workflow triggers. No uptime inference.',
                  runs_by_conclusion=Counter(r['conclusion'] for r in runs),
                  route_order=ROUTES, routes={BASE+route.lstrip('/'): summary([r for r in samples if r['route']==route])
                                             for route in ROUTES}, runs=runs)
    if args.feeds:
        result['scope'] = 'HTML and JSON GET after workflow triggers. No uptime inference.'
        result['feed_order'] = FEEDS
        result['feeds'] = {}
        for path in FEEDS:
            stats = feed_summary([r for r in feeds if r['path'] == path])
            result['feeds'][BASE+path] = stats if args.feed_incidents else stats['successful']
    args.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
    if any(r['outcome'] != 'ok' for r in feeds):
        raise SystemExit('JSON incident recorded, inspect failed runs')


if __name__ == '__main__':
    main()
