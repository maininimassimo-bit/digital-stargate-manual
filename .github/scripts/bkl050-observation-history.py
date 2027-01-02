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
SIX_ROUTES = ROUTES + ('mission-control/', 'observation-planner/')
BASE = 'https://maininimassimo-bit.github.io/digital-stargate-manual/'
REPO = 'maininimassimo-bit/digital-stargate-manual'


def gh(*args):
    return subprocess.check_output(['gh', 'run', *args, '--repo', REPO], encoding='utf8')


def check_diagnostics(row):
    if 'diagnostics' not in row:
        return  # Historical log or request without an HTTP response.
    d = row['diagnostics']
    if (not isinstance(d, dict) or set(d) != {'cache', 'age_s', 'retry_after_s', 'request_id_present', 'via_present'}
            or row.get('status') is None or d['cache'] not in ('HIT', 'MISS', 'other', None)
            or any(type(d[k]) is not bool for k in ('request_id_present', 'via_present'))
            or any(d[k] is not None and (type(d[k]) is not int or not 0 <= d[k] <= 999999999)
                   for k in ('age_s', 'retry_after_s'))):
        raise ValueError('Invalid response diagnostics')


def extract(log, *, include_errors=False):
    lines = [line.split('Z ', 1)[1] for line in log.splitlines()
             if line.startswith('compare\t') and 'Z ' in line]
    starts = [i for i, line in enumerate(lines) if line.startswith('  "scope": "Public static HTML GET,')]
    if len(starts) != 1 or not starts[0]:
        raise ValueError('Missing or ambiguous report')
    report, _ = json.JSONDecoder().raw_decode('\n'.join(lines[starts[0]-1:]))
    rows = report['rows']
    expected = SIX_ROUTES if report['scope'].startswith('Public static HTML GET, six routes,') else ROUTES
    if tuple(row['route'] for row in rows) != expected:
        raise ValueError('Missing, duplicate or reordered routes')
    for row in rows:
        check_diagnostics(row)
        if type(row['elapsed_ms']) is not int or row['elapsed_ms'] < 0:
            raise ValueError('Invalid duration')
        if not row['sample_at'].endswith('+00:00'):
            raise ValueError('Expected UTC')
        datetime.fromisoformat(row['sample_at'])
        # Older probes omitted status on transport errors, including partial reads.
        status = row.get('status')
        if include_errors and row.get('ok') is False and 'error' in row:
            fields = {'route', 'sample_at', 'elapsed_ms', 'ok', 'error'}
            transport = ('TimeoutError', 'URLError', 'HTTPException', 'OSError',
                         'ConnectionResetError', 'ConnectionAbortedError', 'IncompleteRead',
                         'RemoteDisconnected', 'BadStatusLine', 'SSLError')
            if 'status' not in row and set(row) == fields and row['error'] in transport:
                row.update(status=None, outcome='request_error')
                continue
            if type(status) is int and status == 200:
                if set(row) == fields | {'status', 'diagnostics'} and row['error'] in transport:
                    row['outcome'] = 'read_error'
                    continue
                metadata = {'bytes_read', 'final_url', 'html', 'content_marker',
                            'hsts', 'csp_header', 'referrer_header'}
                if (row['error'] in ('UnicodeError', 'UnicodeDecodeError')
                        and set(row) - {'diagnostics'} == fields | metadata | {'status'}
                        and type(row['bytes_read']) is int and row['bytes_read'] > 0
                        and row['final_url'] in (BASE + row['route'].lstrip('/'), None)
                        and all(type(row[k]) is bool for k in metadata - {'bytes_read', 'final_url'})):
                    row['outcome'] = 'decode_error'
                    continue
        if type(status) is not int or type(row['ok']) is not bool:
            raise ValueError('Invalid HTML observation')
        if include_errors and row['ok'] is False and 300 <= status <= 599 and row.get('error') == 'HTTPError':
            if set(row) - {'diagnostics'} != {'route', 'sample_at', 'elapsed_ms', 'ok', 'status', 'error'}:
                raise ValueError('Ambiguous HTTP error')
            row['outcome'] = 'http_error'
            continue
        if status != 200 or 'error' in row:
            raise ValueError('Failed GET')
        checks = ('html', 'content_marker', 'canonical_match', 'page_match', 'heading', 'complete')
        if not all(type(row[key]) is bool for key in checks):
            raise ValueError('Missing identity observation')
        for key in ('hsts', 'csp_header', 'referrer_header'):
            if type(row[key]) is not bool:
                raise ValueError('Missing header observation')
        if row['final_url'] not in (BASE + row['route'].lstrip('/'), None):
            raise ValueError('Unexpected URL')
        valid = row['final_url'] is not None and all(row[k] for k in checks)
        if row['ok'] != valid or (not valid and not include_errors):
            raise ValueError('Failed or inconsistent identity check')
        if include_errors:
            row['outcome'] = 'ok' if valid else 'identity_error'
            row['failed_checks'] = [k for k in checks if not row[k]]
            if row['final_url'] is None:
                row['failed_checks'].append('final_url')
    return rows


FEEDS = ('data/realtime/latest-observation.json', 'data/scientific-session-catalog.json',
         'data/home-session-summary.json')


TRANSFER = 'data/session-package-transfer.json'


def extract_feeds(log, *, include_errors=False):
    prefix = 'BKL050_JSON_GET '
    lines = [line.split('Z ', 1)[1] for line in log.splitlines()
             if line.startswith('compare\t') and 'Z ' in line]
    rows = [json.loads(line[len(prefix):]) for line in lines if line.startswith(prefix)]
    if not all(isinstance(row, dict) for row in rows):
        raise ValueError('Invalid JSON observation')
    expected = FEEDS
    if any('series' in row for row in rows):
        if not all(row.get('series') == 'with_transfer_v1' for row in rows):
            raise ValueError('Mixed or unknown JSON observation series')
        expected = FEEDS + (TRANSFER,)
    if tuple(row.get('path') for row in rows) != expected:
        raise ValueError('Missing, duplicate or reordered JSON observations')
    for row in rows:
        check_diagnostics(row)
        status, outcome = row['status'], row['outcome']
        if status is None:
            allowed = ('request_error',)
        elif type(status) is not int or not 100 <= status <= 599:
            raise ValueError('Invalid HTTP status')
        elif status == 200:
            allowed = ('ok', 'read_error', 'decode_error', 'invalid_json')
            allowed += ('projection_mismatch',) if row['path'] == TRANSFER else ('invalid_shape',)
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


SCRIPTS = ('javascripts/homepage-effects.js', 'javascripts/latest-observation.js',
           'javascripts/observatory-status.js')
CORE_SCRIPTS = (*SCRIPTS, 'javascripts/dsg-enterprise-core.js')


def home_timeout(log):
    """Recognize only a complete Playwright home visibility timeout after script probes."""
    lines = [line.split('Z ', 1)[1].strip() for line in log.splitlines()
             if line.startswith('compare\t') and 'Z ' in line]
    start = 'page.waitForSelector: Timeout 30000ms exceeded.'
    if start not in lines:
        return False
    pos = lines.index(start)
    wait = """- waiting for locator('[data-home-snapshot-state="ready"]') to be visible"""
    tail = lines[pos:]
    if (lines.count(start) != 1 or tail[1:3] != ['Call log:', wait]
            or len(tail) < 6
            or not re.fullmatch(r'at /[^\s]+/\.github/scripts/test-immersive-latest-consistency\.cjs:\d+:\d+ \{', tail[4])
            or tail[3] or "name: 'TimeoutError'" not in tail
            or '##[error]Process completed with exit code 1.' not in tail
            or tail.index("name: 'TimeoutError'") >= tail.index('##[error]Process completed with exit code 1.')
            or any(line.startswith(('BKL050_', 'AssertionError')) for line in tail)):
        raise ValueError('Unrecognized browser failure')
    return True


def extract_scripts(log):
    prefix = 'BKL050_SCRIPT_GET '
    lines = [line.split('Z ', 1)[1] for line in log.splitlines()
             if line.startswith('compare\t') and 'Z ' in line]
    rows = [json.loads(line[len(prefix):]) for line in lines if line.startswith(prefix)]
    if not rows:
        # Legacy HTTP assertion stopped the loop. Never infer later requests.
        failure = 'AssertionError [ERR_ASSERTION]: '
        hits = [i for i, line in enumerate(lines) if line.startswith(failure+'javascripts/')]
        if not hits:
            return []
        if len(hits) != 1:
            raise ValueError('Ambiguous historical script assertion')
        i = hits[0]
        path = lines[i][len(failure):]
        tail = [line.strip() for line in lines[i+1:] if line.strip()]
        if (path not in SCRIPTS or len(tail) < 9 or not re.fullmatch('[1-5][0-9]{2} !== 200', tail[0])
                or not re.fullmatch(r'at .*/test-immersive-latest-consistency\.cjs:\d+:\d+ \{', tail[1])):
            raise ValueError('Unknown historical script failure')
        status = int(tail[0][:3])
        if status == 200 or tail[2:9] != ['generatedMessage: false,', "code: 'ERR_ASSERTION',",
                                          f'actual: {status},', 'expected: 200,', "operator: 'strictEqual',",
                                          "diff: 'simple'", '}']:
            raise ValueError('Inconsistent historical script failure')
        return [dict(path=path, status=status, outcome='http_error', source='legacy_assertion')]
    if not all(isinstance(r, dict) for r in rows):
        raise ValueError('Invalid script series')
    versioned = any('series' in r for r in rows)
    if versioned and not all(r.get('series') == 'with_core_v1' for r in rows):
        raise ValueError('Mixed or unknown script series')
    if (tuple(r.get('path') for r in rows) != (CORE_SCRIPTS if versioned else SCRIPTS)
            or any(line.startswith('AssertionError [ERR_ASSERTION]: javascripts/') for line in lines)):
        raise ValueError('Invalid script series')
    for row in rows:
        status = row.get('status')
        keys = {'path', 'utc', 'status', 'outcome', 'elapsed_ms'}
        if versioned:
            keys.add('series')
        if status is None:
            allowed = ('request_error',)
        elif type(status) is int and 100 <= status <= 599:
            keys.add('diagnostics')
            allowed = ('ok', 'hash_mismatch', 'decode_error', 'read_error') if status == 200 else ('http_error',)
        else:
            raise ValueError('Invalid script status')
        if (set(row) != keys or row['outcome'] not in allowed
                or type(row['elapsed_ms']) is not int or row['elapsed_ms'] < 0
                or not isinstance(row['utc'], str)
                or not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z', row['utc'])):
            raise ValueError('Invalid script observation')
        datetime.fromisoformat(row['utc'].replace('Z', '+00:00'))
        check_diagnostics(row)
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


def script_coverage(runs):
    """Count only recorded GETs, including explicit untimed legacy failures."""
    measured = [r for r in runs if r['attempt'] == 1 and r['conclusion'] in ('success', 'failure')]
    coverage = {}
    for path in CORE_SCRIPTS:
        rows = [row for run in measured for row in run.get('scripts', []) if row['path'] == path]
        timed = [row for row in rows if 'utc' in row]
        if len({r['utc'] for r in timed}) != len(timed):
            raise ValueError('Duplicate script observation')
        successes = [dict(sample_at=r['utc'].replace('Z', '+00:00'), elapsed_ms=r['elapsed_ms'])
                     for r in timed if r['outcome'] == 'ok']
        coverage[BASE+path] = dict(attempts=len(rows), unobserved=len(measured)-len(rows),
                                   untimed=len(rows)-len(timed),
                                   outcomes=Counter(r['outcome'] for r in rows),
                                   successful=summary(successes, html=False) if successes else None)
    return dict(first_success_or_failure_runs=len(measured), scripts=coverage)


def route_summary(rows, incidents):
    if not incidents:
        return summary(rows)
    if len({datetime.fromisoformat(r['sample_at']) for r in rows}) != len(rows):
        raise ValueError('Duplicate HTML observation')
    successful = [r for r in rows if r['ok']]
    return dict(attempts=len(rows), outcomes=Counter(r['outcome'] for r in rows),
                successful=summary(successful) if successful else None)


def verified_gap(run, detail):
    """Recognize only the observed browser-install cancellation before the JSON probe."""
    jobs = detail.get('jobs')
    if (any(detail.get(k) != run[k] for k in ('databaseId', 'attempt', 'status', 'conclusion'))
            or run['attempt'] != 1 or run['conclusion'] != 'cancelled' or run['status'] != 'completed'
            or not isinstance(jobs, list) or len(jobs) != 1):
        raise ValueError('Unverified cancellation')
    job = jobs[0]
    steps = job.get('steps', [])
    html_steps = [step['name'] for step in steps if step.get('name') in (
        'Check four published HTML page identities', 'Check six published HTML page identities')]
    if len(html_steps) != 1:
        raise ValueError('Inspect partial or ambiguous observation')
    expected = [
        ('Install browser', 'cancelled'),
        ('Compare published files and rendered measurements', 'skipped'),
        (html_steps[0], 'skipped'),
    ]
    names = {name for name, _ in expected}
    selected = [(s.get('name'), s.get('conclusion')) for s in steps if s.get('name') in names]
    html_name = expected[-1][0]
    early_html = selected in ([(html_name, status), *expected[:2]] for status in ('success', 'failure'))
    if (job.get('name') != 'compare' or job.get('status') != 'completed'
            or job.get('conclusion') != 'cancelled' or (selected != expected and not early_html)):
        raise ValueError('Inspect partial or ambiguous observation')
    for step in steps:
        if step.get('status') != 'completed':
            raise ValueError('Incomplete step')
        if step.get('name') not in names and step.get('conclusion') not in ('success', 'skipped'):
            raise ValueError('Unexpected failure outside the probes')
    return dict(reason='browser_install_cancelled', html=selected[0][1] if early_html else 'skipped', feeds='skipped')


def planner_state(log):
    lines = re.findall(r'^compare\t[^\t\n]+\t\S+Z BKL050_PLANNER (.*)$', log, re.MULTILINE)
    if not lines:
        return None  # Older deployment, or a previous step did not finish.
    if len(lines) != 1:
        raise ValueError('Ambiguous Planner sample')
    row = json.loads(lines[0])
    if not isinstance(row, dict) or row.get('outcome') not in ('current', 'expired_hidden', 'check_failed'):
        raise ValueError('Invalid Planner outcome')
    expected = {'outcome', 'utc'} if row['outcome'] == 'check_failed' else {'outcome', 'utc', 'run', 'end'}
    if set(row) != expected:
        raise ValueError('Unexpected Planner fields')
    times = {}
    for key in expected - {'outcome'}:
        if not isinstance(row[key], str) or not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z', row[key]):
            raise ValueError('Invalid Planner timestamp')
        times[key] = datetime.fromisoformat(row[key].replace('Z', '+00:00'))
    if 'run' in times:
        age = (times['utc']-times['run']).total_seconds()
        expired = age > 18*3600 or times['utc'] >= times['end']
        if age < 0 or expired != (row['outcome'] == 'expired_hidden'):
            raise ValueError('Planner chronology disagrees with result')
    return row


def attempts(run):
    """Expand only completed compare jobs. Never dispatch or retry a workflow."""
    count = run['attempt']
    if type(count) is not int or count < 1 or run['status'] != 'completed':
        raise ValueError('Invalid attempt count or state')
    if count == 1:
        return [run]
    if not re.fullmatch('[a-f0-9]{40}', run['headSha']):
        raise ValueError('Invalid attempt revision')
    records = []
    for number in range(1, count + 1):
        info = json.loads(gh('view', str(run['databaseId']), '--attempt', str(number), '--json',
                             'databaseId,attempt,event,status,conclusion,headSha,workflowName,jobs'))
        if (any(info.get(key) != run[key] for key in ('databaseId', 'event', 'headSha', 'status'))
                or info.get('workflowName') != 'BKL-050 published observation consistency'
                or type(info.get('attempt')) is not int or info['attempt'] != number
                or info.get('conclusion') not in ('success', 'failure')
                or (number == count and info['conclusion'] != run['conclusion'])
                or not isinstance(info.get('jobs'), list) or len(info['jobs']) != 1):
            raise ValueError('Inconsistent attempt identity or conclusion')
        job = info['jobs'][0]
        if (job.get('name') != 'compare' or job.get('status') != 'completed'
                or job.get('conclusion') != info['conclusion']
                or type(job.get('databaseId')) is not int or job['databaseId'] < 1
                or any(r['jobId'] == job['databaseId'] for r in records)):
            raise ValueError('Inconsistent attempt job')
        start, end = job['startedAt'], job['completedAt']
        if (not all(re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', t) for t in (start, end))
                or end < start or (records and start <= records[-1]['completedAt'])):
            raise ValueError('Invalid or overlapping attempt times')
        records.append(dict(run, attempt=number, conclusion=info['conclusion'],
                            jobId=job['databaseId'], startedAt=start, completedAt=end))
    return records


def verify_attempt_times(run, timestamps):
    start, end = (datetime.fromisoformat(run[k].replace('Z', '+00:00'))
                  for k in ('startedAt', 'completedAt'))
    for text in timestamps:
        stamp = datetime.fromisoformat(text.replace('Z', '+00:00'))
        if not start <= stamp.replace(microsecond=0) <= end:
            raise ValueError('Observation outside attempt')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--created', required=True, help='UTC GitHub creation range')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--feeds', action='store_true', help='Require all recorded JSON GETs, including receipts for newer runs')
    parser.add_argument('--feed-incidents', action='store_true',
                        help='With --feeds save complete reports including JSON failures, then exit 1')
    parser.add_argument('--html-incidents', action='store_true',
                        help='Also retain HTML request, read, decoding, HTTP and identity failures in incident reports')
    parser.add_argument('--record-gaps', action='store_true',
                        help='Retain verified browser-install cancellations in incident reports, then exit 1')
    parser.add_argument('--include-attempts', action='store_true',
                        help='Retain each verified retry separately from first-attempt statistics')
    args = parser.parse_args()
    if args.include_attempts and not args.html_incidents:
        parser.error('--include-attempts requires --html-incidents')
    if args.record_gaps and not args.html_incidents:
        parser.error('--record-gaps requires --html-incidents')
    if args.html_incidents and not args.feed_incidents:
        parser.error('--html-incidents requires --feed-incidents')
    if args.feed_incidents and not args.feeds:
        parser.error('--feed-incidents requires --feeds')
    runs = json.loads(gh('list', '-w', 'bkl050-published-consistency.yml', '--created', args.created,
                         '--limit', '1000', '--json', 'databaseId,createdAt,conclusion,event,status,attempt,headSha'))
    if not runs or len(runs) >= 1000 or len({r['databaseId'] for r in runs}) != len(runs):
        raise ValueError('Empty, truncated or duplicated run list')
    if args.include_attempts:
        runs = [record for run in runs for record in attempts(run)]
    samples = []
    feeds = []
    transfers = []
    for run in sorted(runs, key=lambda r: r['databaseId']):
        if run['status'] != 'completed' or (run['attempt'] != 1 and not args.include_attempts):
            raise ValueError(f'Inspect incomplete or rerun workflow {run["databaseId"]}')
        if run['conclusion'] == 'skipped':
            continue
        if args.record_gaps and run['conclusion'] == 'cancelled':
            detail = json.loads(gh('view', str(run['databaseId']), '--json',
                                   'databaseId,attempt,status,conclusion,jobs'))
            run['gap'] = verified_gap(run, detail)
            if run['gap']['html'] == 'skipped':
                continue
        failed = run['conclusion'] == 'failure'
        if 'gap' not in run and run['conclusion'] != 'success' and not (failed and args.feed_incidents):
            raise ValueError(f'Inspect failed workflow {run["databaseId"]}')
        try:
            selector = ['--attempt', str(run['attempt'])] if args.include_attempts else []
            log = gh('view', str(run['databaseId']), *selector, '--log')
            rows = extract(log, include_errors=args.html_incidents)
            if 'gap' in run:
                six = any(step.get('name') == 'Check six published HTML page identities'
                          for step in detail['jobs'][0]['steps'])
                if len(rows) != len(SIX_ROUTES if six else ROUTES):
                    raise ValueError('HTML step and route count disagree')
            if any('diagnostics' in r for r in rows):
                run['html_diagnostics'] = [r.get('diagnostics') for r in rows]
            if args.html_incidents:
                run['html_status'] = [r['status'] for r in rows]
                run['html_outcome'] = [r['outcome'] for r in rows]
                errors = {r['route']: r['error'] for r in rows if r['outcome'] in
                          ('request_error', 'read_error', 'decode_error')}
                if errors:
                    run['html_errors'] = errors
                run['failed_checks'] = {r['route']: r['failed_checks'] for r in rows if r.get('failed_checks')}
            if 'gap' in run:
                if ('BKL050_JSON_GET ' in log or 'BKL050_SCRIPT_GET ' in log or
                        (run['gap']['html'] == 'success') != all(row['ok'] for row in rows)):
                    raise ValueError('Observation gap and logged results disagree')
            elif args.feeds:
                planner = planner_state(log)
                if planner:
                    run['planner'] = planner
                    if 'jobId' in run:
                        verify_attempt_times(run, [planner['utc']])
                observations = extract_feeds(log, include_errors=args.feed_incidents)
                scripts = extract_scripts(log)
                if 'jobId' in run:
                    passes = re.findall(r'^compare\t[^\t\n]+\t(\S+Z) chromium \d{4}-\d\d-\d\d_\d{4}-\d\d-\d\d \[.*\] PASS$',
                                        log, re.MULTILINE)
                    if not failed and (len(passes) != 1 or not scripts or observations[-1]['path'] != TRANSFER):
                        raise ValueError('Missing or ambiguous completed browser check')
                    verify_attempt_times(run, passes)
                    verify_attempt_times(run, [r['sample_at'] for r in rows] +
                                         [r['utc'] for r in observations + scripts if 'utc' in r])
                if scripts:
                    if any(r['outcome'] != 'ok' for r in observations):
                        raise ValueError('Unexpected script probes after JSON failure')
                    run['scripts'] = scripts
                if home_timeout(log):
                    if (not failed or not args.html_incidents or len(scripts) not in (len(SCRIPTS), len(CORE_SCRIPTS))
                            or observations[-1]['path'] != TRANSFER or not all(r['ok'] for r in rows)
                            or any(r['outcome'] != 'ok' for r in observations + scripts)):
                        raise ValueError('Browser timeout and probes disagree')
                    run['browser_incident'] = dict(stage='home_snapshot_visible', timeout_ms=30000)
                if planner and ('browser_incident' in run or any(not r['ok'] for r in rows)
                                or any(r['outcome'] != 'ok' for r in observations + scripts)):
                    raise ValueError('Unexpected Planner probe after failed checks')
                if failed != (bool(planner and planner['outcome'] == 'check_failed')
                              or 'browser_incident' in run or any(not r['ok'] for r in rows)
                              or any(r['outcome'] != 'ok' for r in observations + scripts)):
                    raise ValueError('Workflow and observation outcomes disagree')
                # Keep the three historical columns stable across mixed release ranges.
                if observations[-1]['path'] == TRANSFER:
                    transfer = observations.pop()
                    if run['attempt'] == 1:
                        transfers.append(transfer)
                    run['transfer'] = {key: transfer[key] for key in ('status', 'outcome', 'elapsed_ms', 'utc')}
                    if 'diagnostics' in transfer:
                        run['transfer']['diagnostics'] = transfer['diagnostics']
                if any('diagnostics' in r for r in observations):
                    run['feed_diagnostics'] = [r.get('diagnostics') for r in observations]
                if args.feed_incidents:
                    run['feed_status'] = [r['status'] for r in observations]
                    run['feed_outcome'] = [r['outcome'] for r in observations]
                run['feed_ms'] = [r['elapsed_ms'] for r in observations]
                run['feed_utc'] = [r['utc'] for r in observations]
                if run['attempt'] == 1:
                    feeds.extend(observations)
        except (KeyError, ValueError) as exc:
            raise ValueError(f'Run {run["databaseId"]}: {exc}') from exc
        if run['attempt'] == 1:
            samples.extend(rows)
        run['html_routes'] = [r['route'] for r in rows]
        run['ms'] = [r['elapsed_ms'] for r in rows]
        run['utc'] = [r['sample_at'] for r in rows]
    if not samples:
        raise ValueError('No measurements')
    first = [r for r in runs if r['attempt'] == 1]
    observed = SIX_ROUTES if any(r['route'] == SIX_ROUTES[-1] for r in samples) else ROUTES
    result = dict(created=args.created, scope='Static GET after workflow triggers. No uptime inference.',
                  runs_by_conclusion=Counter(r['conclusion'] for r in first),
                  route_order=observed, routes={BASE+route.lstrip('/'): route_summary([r for r in samples if r['route']==route], args.html_incidents)
                                             for route in observed}, runs=first)
    if args.feeds:
        result['scope'] = 'HTML and JSON GET after workflow triggers, script probes where available. No uptime inference.'
        result['script_coverage'] = script_coverage(first)
        result['feed_order'] = FEEDS
        result['feeds'] = {}
        for path in FEEDS:
            stats = feed_summary([r for r in feeds if r['path'] == path])
            result['feeds'][BASE+path] = stats if args.feed_incidents else stats['successful']
    if transfers:
        stats = feed_summary(transfers)
        result['transfer'] = dict(path=TRANSFER, **stats)
    if args.include_attempts:
        result['scope'] += ' Statistics cover first attempts only.'
        result['retries'] = [r for r in runs if r['attempt'] > 1]
        result['attempts_by_conclusion'] = Counter(r['conclusion'] for r in runs)
    args.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
    if any(not r['ok'] for r in samples):
        raise SystemExit('HTML incident recorded, inspect failed runs')
    if any(r['outcome'] != 'ok' for r in feeds + transfers):
        raise SystemExit('JSON incident recorded, inspect failed runs')
    if any(r['outcome'] != 'ok' for run in runs for r in run.get('scripts', [])):
        raise SystemExit('Script incident recorded, inspect failed runs')
    if any(run.get('planner', {}).get('outcome') == 'check_failed' for run in runs):
        raise SystemExit('Planner incident recorded, inspect failed runs')
    if any('browser_incident' in run for run in runs):
        raise SystemExit('Browser incident recorded, inspect failed runs')
    if any(r['attempt'] > 1 and r['conclusion'] == 'failure' for r in runs):
        raise SystemExit('Retry incident recorded, inspect failed attempts')
    if any('gap' in run for run in runs):
        raise SystemExit('Observation gap recorded, inspect cancelled runs')


if __name__ == '__main__':
    main()
