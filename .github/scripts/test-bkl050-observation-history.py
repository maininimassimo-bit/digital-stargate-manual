"""Offline checks for BKL-050 workflow log extraction and aggregation."""
import json
import runpy
import unittest
import tempfile
from unittest.mock import patch
from pathlib import Path

history = runpy.run_path(str(Path(__file__).with_name('bkl050-observation-history.py')))


def fixture():
    return [dict(route=route, elapsed_ms=30, sample_at='2026-12-20T09:00:00+00:00',
                 final_url=history['BASE']+route.lstrip('/'), status=200, ok=True,
                 html=True, content_marker=True, canonical_match=True, page_match=True,
                 heading=True, complete=True, hsts=True, csp_header=False, referrer_header=False)
            for route in history['ROUTES']]


def log(rows):
    report = json.dumps(dict(scope='Public static HTML GET, test', rows=rows), indent=2)
    return '\n'.join('compare\tUNKNOWN STEP\t2026-12-20T09:00:00Z '+line for line in report.splitlines())


class History(unittest.TestCase):
    def test_planner(self):
        parse = history['planner_state']
        prefix = 'compare\tSTEP\t2027-01-02T08:39:34Z BKL050_PLANNER '
        row = dict(outcome='expired_hidden', utc='2027-01-02T08:39:33.373Z',
                   run='2027-01-01T12:00:00.000Z', end='2027-01-03T07:00:00.000Z')
        self.assertIsNone(parse('historical'))
        self.assertEqual(parse(prefix+json.dumps(row)), row)
        current = dict(row, utc='2027-01-02T06:00:00.000Z', outcome='current')
        self.assertEqual(parse(prefix+json.dumps(current)), current)
        for invalid in [dict(row, outcome='current'), dict(current, end=current['utc']),
                        dict(row, extra='unknown'), dict(row, utc='invalid'),
                        dict(row, outcome='check_failed'), dict(row, run=row['end'])]:
            with self.assertRaises(ValueError):
                parse(prefix+json.dumps(invalid))
        with self.assertRaises(ValueError):
            parse((prefix+json.dumps(row)+'\n')*2)

    def test_route_versions(self):
        rows = fixture()
        for route in history['SIX_ROUTES'][4:]:
            rows.append(dict(rows[0], route=route, final_url=history['BASE']+route))
        def six(items):
            return log(items).replace('HTML GET, test', 'HTML GET, six routes, test')
        extract = history['extract']
        self.assertEqual(len(extract(log(rows[:4]))), 4)
        self.assertEqual(len(extract(six(rows))), 6)
        for invalid in [log(rows), six(rows[:4]), six(rows[:5]), six(rows[::-1]),
                        six(rows[:-1]+[rows[-2]])]:
            with self.assertRaises(ValueError):
                extract(invalid)

        runs = [dict(databaseId=i, status='completed', attempt=1, conclusion='success')
                for i in [1, 2]]
        def fake(action, *args):
            if action == 'list':
                return json.dumps(runs)
            return log(rows[:4]) if args[0]=='1' else six(rows).replace('09:00:00', '09:01:00')

        with tempfile.TemporaryDirectory() as tmp, patch.dict(history['main'].__globals__, gh=fake):
            path = Path(tmp)/'mixed.json'
            with patch('sys.argv', ['audit', '--created', 'test', '--output', str(path)]):
                history['main']()
            result = json.loads(path.read_text('utf8'))
            self.assertEqual(result['route_order'], list(history['SIX_ROUTES']))
            self.assertEqual([len(run['html_routes']) for run in result['runs']], [4, 6])
            for i, route in enumerate(result['route_order']):
                self.assertEqual(result['routes'][history['BASE']+route.lstrip('/')]['n'], 2 if i<4 else 1)

    def test_script_coverage(self):
        paths = history['CORE_SCRIPTS']
        def sample(i, ms):
            return dict(path=paths[0], utc=f'2026-12-31T23:00:0{i}.000Z', elapsed_ms=ms, outcome='ok')
        runs = [dict(attempt=1, conclusion='success', scripts=[sample(0, 40)]),
                dict(attempt=1, conclusion='success', scripts=[sample(4, 20)]),
                dict(attempt=1, conclusion='failure', scripts=[dict(path=paths[1], outcome='http_error')]),
                dict(attempt=1, conclusion='failure'),
                dict(attempt=2, conclusion='success', scripts=[sample(5, 800)]),
                dict(attempt=1, conclusion='skipped'), dict(attempt=1, conclusion='cancelled')]
        report = history['script_coverage'](runs)
        self.assertEqual(report['first_success_or_failure_runs'], 4)
        one, two, _, core = report['scripts'].values()
        self.assertEqual((one['attempts'], one['unobserved']), (2, 2))
        stats = one['successful']
        self.assertEqual((stats['median_ms'], stats['p95_ms'], stats['longest_gap_s']), (30, 40, 4))
        self.assertEqual(two, dict(attempts=1, unobserved=3, untimed=1,
                                   outcomes={'http_error': 1}, successful=None))
        self.assertEqual((core['attempts'], core['unobserved'], core['successful']), (0, 4, None))
        with self.assertRaisesRegex(ValueError, 'Duplicate script observation'):
            history['script_coverage'](runs + runs[:1])

    def test_attempt_history(self):
        run = dict(databaseId=55, attempt=2, status='completed', event='workflow_run',
                   headSha='a'*40, conclusion='success')
        details, logs = {}, {}
        for number in (1, 2):
            stamp = f'2026-12-20T09:0{number}:00'
            status = 'failure' if number == 1 else 'success'
            job = dict(databaseId=number, name='compare', status='completed', conclusion=status,
                       startedAt=stamp+'Z', completedAt=stamp[:-2]+'59Z')
            details[number] = dict(run, attempt=number, conclusion=status, jobs=[job],
                                   workflowName='BKL-050 published observation consistency')
            lines = [log(fixture()).replace('09:00:00', stamp[-8:])]
            for paths, tag, series in [
                ((*history['FEEDS'], history['TRANSFER']), 'JSON', 'with_transfer_v1'),
                (history['CORE_SCRIPTS'], 'SCRIPT', 'with_core_v1')
            ]:
                for path in paths:
                    failure = number == 1 and path == history['CORE_SCRIPTS'][-1]
                    row = dict(path=path, utc=stamp+'.001Z', status=503 if failure else 200,
                               outcome='http_error' if failure else 'ok', elapsed_ms=8, series=series)
                    if tag == 'SCRIPT':
                        row['diagnostics'] = dict(cache='MISS', age_s=0, retry_after_s=None,
                                                  request_id_present=True, via_present=True)
                    lines.append(f'compare\tSTEP\t{stamp}Z BKL050_{tag}_GET '+json.dumps(row))
            if number == 2:
                lines.append(f'compare\tSTEP\t{stamp}Z chromium 2026-07-14_2026-07-15 [ 1 ] PASS')
            logs[number] = '\n'.join(lines)

        def fake(action, *args):
            if action == 'list':
                return json.dumps([run])
            self.assertEqual((action, *args[:2]), ('view', '55', '--attempt'))
            n = int(args[2])
            return logs[n] if args[-1] == '--log' else json.dumps(details[n])

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'attempts.json'
            argv = ['audit', '--created', 'test', '--output', str(out), '--feeds',
                    '--feed-incidents', '--html-incidents']
            with patch('sys.argv', argv), patch.dict(history['main'].__globals__, gh=fake):
                with self.assertRaisesRegex(ValueError, 'rerun'):
                    history['main']()
                argv.append('--include-attempts')
                with self.assertRaisesRegex(SystemExit, 'Script incident recorded'):
                    history['main']()
                report = json.loads(out.read_bytes())
                self.assertEqual(report['runs_by_conclusion'], {'failure': 1})
                self.assertEqual(report['attempts_by_conclusion'], {'failure': 1, 'success': 1})
                self.assertEqual(report['retries'][0]['attempt'], 2)
                self.assertEqual(report['transfer']['attempts'], 1)
                self.assertEqual(report['runs'][0]['scripts'][-1]['status'], 503)
                for target, change in [(details[1], dict(headSha='b'*40)), (details[2], dict(attempt=1)),
                                       (details[2], dict(conclusion='failure')), (details[1], dict(jobs=[])),
                                       (details[2]['jobs'][0], dict(databaseId=1)),
                                       (details[2]['jobs'][0], dict(startedAt='2026-12-20T09:01:01Z'))]:
                    with patch.dict(target, change), self.assertRaises(ValueError):
                        history['main']()
                for bad in [logs[2].replace('09:02:00', '09:01:00'), logs[2].replace(' PASS','')]:
                    with patch.dict(logs, {2:bad}), self.assertRaises(ValueError):
                        history['main']()

    def test_extract(self):
        rows = fixture()
        self.assertEqual(history['extract'](log(rows)), rows)
        for bad in ['', log(rows)[:-1], log(rows)+'\n'+log(rows), log(rows[:-1]),
                    log(rows[::-1]), log(rows[:3]+[rows[0]])]:
            with self.assertRaises(ValueError):
                history['extract'](bad)

    def test_invalid_sample(self):
        for key, value in [('status', 404), ('ok', False), ('elapsed_ms', -1), ('elapsed_ms', True),
                           ('heading', False), ('page_match', False), ('complete', False),
                           ('final_url', 'https://example.org'), ('sample_at', 'invalid'), ('hsts', None)]:
            rows = fixture()
            rows[1][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                history['extract'](log(rows))

    def test_feeds(self):
        def encode(rows):
            return '\n'.join('compare\tUNKNOWN STEP\t2026-12-21T07:00:00Z BKL050_JSON_GET ' +
                             json.dumps(row) for row in rows)

        rows = [dict(path=p, utc='2026-12-21T07:00:00.123Z', status=200, outcome='ok', elapsed_ms=2)
                for p in history['FEEDS']]
        extract = history['extract_feeds']
        combined = encode(rows)+'\n'+log(fixture())
        self.assertEqual(extract(combined), rows)
        self.assertEqual(history['extract'](combined), fixture())
        for bad in ['', encode(rows[:-1]), encode(rows[::-1]), encode(rows+rows),
                    encode(rows).replace('compare\t', 'unrelated\t'), encode(rows)[:-1]]:
            with self.assertRaises(ValueError):
                extract(bad)
        for key, value in [('status', 503), ('status', 200.0), ('outcome', 'invalid_json'),
                           ('utc', '2026-12-21T07:00:00.123'), ('utc', '2026-13-21T07:00:00.123Z'),
                           ('elapsed_ms', -1), ('elapsed_ms', True), ('path', 'other')]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                extract(encode([rows[0], dict(rows[1], **{key: value}), rows[2]]))
        result = history['summary']([dict(sample_at='2026-12-21T07:00:00+00:00', elapsed_ms=2)], html=False)
        self.assertNotIn('headers', result)
        self.assertIsNone(result['longest_gap_s'])

    def test_diagnostics(self):
        valid = dict(cache='HIT', age_s=0, retry_after_s=None, request_id_present=True, via_present=False)
        for override in [dict(age_s=True), dict(age_s=-1), dict(retry_after_s=10**9), dict(cache='secret'),
                         dict(via_present=1), dict(cookie='secret')]:
            with self.assertRaises(ValueError):
                history['check_diagnostics'](dict(status=503, diagnostics={**valid, **override}))
        with self.assertRaises(ValueError):
            history['check_diagnostics'](dict(status=None, diagnostics=valid))

    def test_cancelled_before_probes(self):
        run = dict(databaseId=2, status='completed', conclusion='cancelled', attempt=1)
        steps = [dict(name=name, conclusion=result, status='completed') for name, result in [
            ('Install browser', 'cancelled'),
            ('Compare published files and rendered measurements', 'skipped'),
            ('Check four published HTML page identities', 'skipped')]]
        job = dict(name='compare', status='completed', conclusion='cancelled', steps=steps)
        detail = dict(run, jobs=[job])
        for bad in [dict(databaseId=1), dict(attempt=2), dict(jobs=[]), dict(jobs=[job, job]),
                    dict(jobs=[dict(job, name='other')]), dict(jobs=[dict(job, steps=steps[:2])]),
                    dict(jobs=[dict(job, steps=steps[::-1])]), dict(jobs=[dict(job, steps=steps*2)]),
                    dict(jobs=[dict(job, steps=[steps[0], dict(steps[1], conclusion='success'), steps[2]])]),
                    dict(jobs=[dict(job, steps=[dict(steps[0], conclusion='failure'), *steps[1:]])])]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                history['verified_gap'](run, dict(detail, **bad))

        rows = [dict(path=p, utc='2026-12-21T07:00:00.123Z', status=200, outcome='ok', elapsed_ms=2)
                for p in history['FEEDS']]
        sample = log(fixture())+'\n'+'\n'.join(
            'compare\tSTEP\t2026-12-21T07:00:00Z BKL050_JSON_GET '+json.dumps(row) for row in rows)

        def fake(action, *args):
            if action == 'list':
                return json.dumps([dict(run, databaseId=1, conclusion='success'), run])
            if args[0] == '1':
                return sample
            self.assertIn('--json', args)
            return json.dumps(detail)

        with tempfile.TemporaryDirectory() as tmp, patch.dict(history['main'].__globals__, gh=fake):
            path = Path(tmp)/'history.json'
            args = ['audit', '--created', 'test', '--output', str(path), '--feeds',
                    '--feed-incidents', '--html-incidents']
            with patch('sys.argv', args), self.assertRaisesRegex(ValueError, 'failed workflow'):
                history['main']()
            self.assertFalse(path.exists())
            with patch('sys.argv', args+['--record-gaps']), self.assertRaisesRegex(SystemExit, 'gap recorded'):
                history['main']()
            result = json.loads(path.read_text(encoding='utf8'))
            self.assertEqual(result['runs_by_conclusion'], {'success': 1, 'cancelled': 1})
            self.assertEqual(result['runs'][1]['gap']['reason'], 'browser_install_cancelled')
            self.assertNotIn('ms', result['runs'][1])
            self.assertNotIn('feed_ms', result['runs'][1])
            self.assertEqual(result['runs'][0]['html_status'], [200]*4)

    def test_html_retained_when_browser_install_cancelled(self):
        run = dict(databaseId=3, status='completed', conclusion='cancelled', attempt=1)
        steps = [dict(name=name, conclusion=result, status='completed') for name, result in [
            ('Check four published HTML page identities', 'success'),
            ('Install browser', 'cancelled'),
            ('Compare published files and rendered measurements', 'skipped')]]
        job = dict(name='compare', status='completed', conclusion='cancelled', steps=steps)
        detail = dict(run, jobs=[job])
        rows = fixture()
        extra = ''

        def fake(action, *args):
            if action == 'list':
                return json.dumps([run])
            return json.dumps(detail) if '--json' in args else log(rows)+extra

        with tempfile.TemporaryDirectory() as tmp, patch.dict(history['main'].__globals__, gh=fake):
            path = Path(tmp)/'partial.json'
            args = ['audit', '--created', 'test', '--output', str(path), '--feeds',
                    '--feed-incidents', '--html-incidents', '--record-gaps']
            with patch('sys.argv', args):
                with self.assertRaisesRegex(SystemExit, 'gap recorded'):
                    history['main']()
                report = json.loads(path.read_text(encoding='utf8'))
                self.assertEqual(report['runs'][0]['html_status'], [200]*4)
                steps[0]['name'] = 'Check six published HTML page identities'
                with self.assertRaisesRegex(ValueError, 'route count disagree'):
                    history['main']()
                steps[0]['name'] = 'Check four published HTML page identities'
                self.assertNotIn('transfer', report)
                self.assertTrue(all(f['attempts'] == 0 for f in report['feeds'].values()))
                extra = '\ncompare\tSTEP\t2026-12-20T09:00:00Z BKL050_JSON_GET {}'
                with self.assertRaisesRegex(ValueError, 'disagree'):
                    history['main']()
                extra = ''
                steps[0]['conclusion'] = 'failure'
                with self.assertRaisesRegex(ValueError, 'disagree'):
                    history['main']()
                rows[0] = dict(route='/', ok=False, sample_at='2026-12-20T09:00:00+00:00',
                               status=503, error='HTTPError', elapsed_ms=88)
                with self.assertRaisesRegex(SystemExit, 'HTML incident recorded'):
                    history['main']()
                self.assertEqual(json.loads(path.read_text())['runs'][0]['html_status'], [503, 200, 200, 200])
                rows.pop()
                with self.assertRaises(ValueError):
                    history['main']()

    def test_incident_report(self):
        rows = [dict(path=p, utc='2026-12-21T07:00:00.123Z', status=200, outcome='ok', elapsed_ms=2)
                for p in history['FEEDS']]

        html = fixture()

        planner = ''
        def report():
            return log(html)+planner+'\n'+'\n'.join(
                'compare\tSTEP\t2026-12-21T07:00:00Z BKL050_JSON_GET '+json.dumps(row) for row in rows)

        def invoke(path, conclusion, incident, include_html=False):
            runs = [dict(databaseId=1, status='completed', attempt=1, conclusion=conclusion)]
            args = ['audit', '--created', 'test', '--output', str(path), '--feeds']
            if incident:
                args.append('--feed-incidents')
            if include_html:
                args.append('--html-incidents')
            with patch('sys.argv', args), patch.dict(history['main'].__globals__,
                    gh=lambda action, *rest: json.dumps(runs) if action == 'list' else report()):
                history['main']()

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'history.json'
            diag = dict(cache='MISS', age_s=0, retry_after_s=120, request_id_present=True, via_present=True)
            rows[-1].update(status=503, outcome='http_error', diagnostics=diag)
            for conclusion, incident in [('failure', False), ('success', True)]:
                with self.assertRaises(ValueError):
                    invoke(path, conclusion, incident)
                self.assertFalse(path.exists())
            with self.assertRaisesRegex(SystemExit, 'incident recorded'):
                invoke(path, 'failure', True)
            result = json.loads(path.read_text(encoding='utf8'))
            self.assertEqual(len(result['routes']), 4)
            self.assertEqual(result['runs'][0]['feed_diagnostics'], [None, None, diag])
            self.assertEqual(result['runs'][0]['feed_status'], [200, 200, 503])
            self.assertEqual(result['feeds'][history['BASE']+rows[-1]['path']],
                             dict(attempts=1, outcomes={'http_error': 1}, successful=None))
            self.assertEqual(result['feeds'][history['BASE']+rows[0]['path']]['successful']['n'], 1)
            for outcome in ('read_error', 'decode_error', 'invalid_shape'):
                rows[-1].update(status=200, outcome=outcome)
                with self.assertRaisesRegex(SystemExit, 'JSON incident recorded'):
                    invoke(path, 'failure', True)
                recorded = json.loads(path.read_text(encoding='utf8'))
                self.assertEqual(recorded['runs'][0]['feed_status'], [200]*3)
                self.assertEqual(recorded['runs'][0]['feed_outcome'], ['ok', 'ok', outcome])
                self.assertEqual(recorded['feeds'][history['BASE']+rows[-1]['path']],
                                 dict(attempts=1, outcomes={outcome: 1}, successful=None))
            rows[-1].update(status=200, outcome='ok')
            with self.assertRaises(ValueError):
                invoke(path, 'failure', True)

            planner = '\ncompare\tSTEP\t2026-12-21T07:00:00Z BKL050_PLANNER '+json.dumps(
                dict(outcome='check_failed', utc='2026-12-21T07:00:00.000Z'))
            with self.assertRaisesRegex(SystemExit, 'Planner incident recorded'):
                invoke(path, 'failure', True)
            self.assertEqual(json.loads(path.read_text())['runs'][0]['planner']['outcome'], 'check_failed')
            with self.assertRaises(ValueError):
                invoke(path, 'success', True)
            planner = ''
            html[0] = dict(route='/', ok=False, sample_at='2026-12-21T07:00:00+00:00',
                           status=503, error='HTTPError', elapsed_ms=88, diagnostics=diag)
            with self.assertRaises(ValueError):
                invoke(path, 'failure', True)
            with self.assertRaisesRegex(SystemExit, 'HTML incident recorded'):
                invoke(path, 'failure', True, True)
            result = json.loads(path.read_text(encoding='utf8'))
            self.assertEqual(result['runs'][0]['html_diagnostics'], [diag, None, None, None])
            self.assertEqual(result['runs'][0]['html_status'], [503, 200, 200, 200])
            self.assertEqual(result['routes'][history['BASE']]['successful'], None)
            self.assertEqual(result['runs'][0]['feed_outcome'], ['ok']*3)
            html[0] = dict(fixture()[0], ok=False, heading=False)
            with self.assertRaisesRegex(SystemExit, 'HTML incident recorded'):
                invoke(path, 'failure', True, True)
            result = json.loads(path.read_text(encoding='utf8'))
            self.assertEqual(result['runs'][0]['failed_checks'], {'/': ['heading']})
            html[0] = dict(route='/', ok=False, sample_at='2026-12-21T07:00:00+00:00',
                           error='TimeoutError', elapsed_ms=15000)
            with self.assertRaises(ValueError):
                invoke(path, 'success', True, True)
            with self.assertRaisesRegex(SystemExit, 'HTML incident recorded'):
                invoke(path, 'failure', True, True)
            result = json.loads(path.read_text(encoding='utf8'))
            self.assertEqual(result['runs'][0]['html_status'], [None, 200, 200, 200])
            self.assertEqual(result['runs'][0]['html_errors'], {'/': 'TimeoutError'})
            self.assertEqual(result['routes'][history['BASE']],
                             dict(attempts=1, outcomes={'request_error': 1}, successful=None))
            self.assertEqual(result['routes'][history['BASE']+'status/']['successful']['n'], 1)
            html[0] = fixture()[0]
            for row in rows:
                row['series'] = 'with_transfer_v1'
            with self.assertRaises(ValueError):
                history['extract_feeds'](report())
            rows.append(dict(rows[0], path=history['TRANSFER']))
            invoke(path, 'success', True)
            result = json.loads(path.read_text(encoding='utf8'))
            self.assertEqual(result['runs'][0]['feed_status'], [200]*3)
            self.assertEqual(result['transfer']['successful']['n'], 1)
            self.assertNotIn('diagnostics', result['runs'][0]['transfer'])
            rows[-1].update(diagnostics=diag, ignored='not part of the report')
            invoke(path, 'success', True)
            transfer = json.loads(path.read_text(encoding='utf8'))['runs'][0]['transfer']
            self.assertEqual(transfer['diagnostics'], diag)
            self.assertNotIn('ignored', transfer)
            rows[-1]['outcome'] = 'projection_mismatch'
            with self.assertRaisesRegex(SystemExit, 'JSON incident recorded'):
                invoke(path, 'failure', True)
            result = json.loads(path.read_text(encoding='utf8'))
            self.assertEqual(result['transfer']['outcomes'], {'projection_mismatch': 1})
            self.assertEqual(result['runs'][0]['transfer']['status'], 200)
            self.assertEqual(result['runs'][0]['transfer']['diagnostics'], diag)
            rows[-1].update(status=503, outcome='http_error')
            with self.assertRaisesRegex(SystemExit, 'JSON incident recorded'):
                invoke(path, 'failure', True)
            result = json.loads(path.read_text(encoding='utf8'))
            self.assertEqual(result['runs'][0]['transfer']['diagnostics'], diag)
            self.assertEqual(result['transfer']['outcomes'], {'http_error': 1})
            rows[-1]['diagnostics'] = dict(diag, raw_header='not allowed')
            with self.assertRaisesRegex(ValueError, 'Invalid response diagnostics'):
                invoke(path, 'failure', True)
            rows[-1]['diagnostics'] = diag
            rows[-1].pop('series')
            with self.assertRaises(ValueError):
                history['extract_feeds'](report(), include_errors=True)
            rows.pop()
            for row in rows:
                row.pop('series')
            rows[-1].pop('diagnostics')

        for status, outcome in [(None, 'request_error'), (200, 'read_error'), (200, 'decode_error'),
                                (200, 'invalid_json'), (200, 'invalid_shape')]:
            rows[-1].update(status=status, outcome=outcome)
            self.assertEqual(history['extract_feeds'](report(), include_errors=True), rows)
            with self.assertRaises(ValueError):
                history['extract_feeds'](report())
        for status, outcome in [(None, 'read_error'), (503, 'decode_error'), (None, 'ok'), (503, 'ok'), (200, 'http_error'), (700, 'http_error')]:
            rows[-1].update(status=status, outcome=outcome)
            with self.assertRaises(ValueError):
                history['extract_feeds'](report(), include_errors=True)
        with self.assertRaises(ValueError):
            history['feed_summary']([rows[0], rows[0]])

    def test_html_incidents(self):
        failed = dict(route='/', ok=False, sample_at='2026-12-21T07:00:00+00:00',
                      status=503, error='HTTPError', elapsed_ms=88)
        def parse(first):
            return history['extract'](log([first]+fixture()[1:]), include_errors=True)
        for bad in [dict(failed, ok=True), dict(failed, status=200), dict(failed, status=600),
                    dict(failed, status=503.0), dict(failed, html=True), dict(failed, error='TimeoutError'),
                    dict(fixture()[0], ok=False), dict(fixture()[0], complete=False)]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse(bad)
        error = parse(failed)[0]
        success = parse(fixture()[0])[0]
        identity = parse(dict(fixture()[0], ok=False, final_url=None))[0]
        self.assertEqual(identity['failed_checks'], ['final_url'])
        stats = history['route_summary']([error, success], True)
        self.assertEqual(stats['outcomes'], {'http_error': 1, 'ok': 1})
        self.assertEqual(stats['successful']['max_ms'], 30)
        with self.assertRaises(ValueError):
            history['route_summary']([error, error], True)

    def test_transport(self):
        failed = dict(route='/', ok=False, sample_at='2026-12-21T07:00:00+00:00',
                      error='TimeoutError', elapsed_ms=15000)
        diag = dict(cache='MISS', age_s=0, retry_after_s=None, request_id_present=True, via_present=True)
        read = dict(failed, status=200, diagnostics=diag)
        decode = dict(read, bytes_read=4, html=True, final_url=history['BASE'], content_marker=False,
                      hsts=True, csp_header=False, referrer_header=False, error='UnicodeDecodeError')

        def parse(first, incidents=True):
            return history['extract'](log([first]+fixture()[1:]), include_errors=incidents)[0]

        for row, expected in [(failed, 'request_error'), (dict(failed, error='URLError'), 'request_error'),
                              (read, 'read_error'), (decode, 'decode_error')]:
            with self.assertRaises(ValueError):
                parse(row, False)
            incident = parse(row)
            self.assertEqual(incident['outcome'], expected)
            stats = history['route_summary']([incident, parse(fixture()[0])], True)
            self.assertEqual(stats['successful']['max_ms'], 30)
            self.assertEqual(stats['successful']['headers']['hsts'], 1)
        for bad in (dict(failed, ok=True), dict(failed, status=None), dict(failed, status=200),
                    dict(failed, error='private'), dict(failed, diagnostics=diag), dict(failed, message='private'),
                    dict(read, status=503), dict(read, status=200.0), dict(read, error='UnicodeError'),
                    dict(decode, bytes_read=True), dict(decode, final_url='private'), dict(decode, heading=False)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse(bad)

    def test_script_series(self):
        diagnostic = dict(cache='MISS', age_s=0, retry_after_s=None, request_id_present=True, via_present=True)
        rows = [dict(path=p, utc='2026-12-24T12:36:16.123Z', status=200, outcome='ok',
                     diagnostics=diagnostic, elapsed_ms=23) for p in history['SCRIPTS']]
        rows[1].update(status=503, outcome='http_error')

        def render(items):
            return '\n'.join('compare\tSTEP\t2026-12-24T12:36:16Z BKL050_SCRIPT_GET '+json.dumps(r) for r in items)

        parse = history['extract_scripts']
        self.assertEqual(parse(render(rows)), rows)
        self.assertEqual(parse('old log'), [])
        current = [dict(row, series='with_core_v1') for row in rows]
        current.append(dict(current[0], path=history['CORE_SCRIPTS'][-1]))
        self.assertEqual(parse(render(current)), current)
        for invalid in [current[:3], rows + current[3:], current[::-1],
                        current + current[-1:], [dict(r, series='unknown') for r in current],
                        current[:3] + [dict(current[-1], outcome='ok', status=503)],
                        rows + [dict(rows[0], path=current[-1]['path'])]]:
            with self.assertRaises(ValueError):
                parse(render(invalid))
        for bad in [rows[:2], rows[::-1], rows+rows, [None]*3]:
            with self.assertRaises(ValueError):
                parse(render(bad))
        for change in (dict(status=True), dict(status=200), dict(status=None), dict(message='private'),
                       dict(diagnostics={}), dict(utc='bad'), dict(outcome='ok'), dict(elapsed_ms=-1)):
            with self.assertRaises(ValueError):
                parse(render([rows[0], dict(rows[1], **change), rows[2]]))
        run = dict(databaseId=1, status='completed', attempt=1, conclusion='failure')
        feeds = [dict(path=p, utc='2026-12-24T12:36:15.123Z', status=200, outcome='ok', elapsed_ms=2,
                      series='with_transfer_v1') for p in (*history['FEEDS'], history['TRANSFER'])]
        text = log(fixture())+'\n'+''.join('compare\tSTEP\t2026-12-24T12:36:15Z BKL050_JSON_GET '+
                                          json.dumps(f)+'\n' for f in feeds)+render(rows)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'report.json'
            args = ['audit','--created','test','--output',str(path),'--feeds','--feed-incidents','--html-incidents']
            with patch('sys.argv', args), patch.dict(history['main'].__globals__,
                    gh=lambda action,*rest: json.dumps([run]) if action=='list' else text):
                with self.assertRaisesRegex(SystemExit, 'Script incident recorded'):
                    history['main']()
                report = json.loads(path.read_bytes())['runs'][0]
                self.assertEqual(report['scripts'], rows)
                self.assertEqual(report['transfer']['outcome'], 'ok')
                run['conclusion'] = 'success'
                with self.assertRaisesRegex(ValueError, 'disagree'):
                    history['main']()

                # A failed core probe must survive reporting even when the other three pass.
                run['conclusion'] = 'failure'
                newer = [dict(r, status=200, outcome='ok') for r in current]
                newer[-1].update(status=503, outcome='http_error')
                text = text.replace(render(rows), render(newer))
                with self.assertRaisesRegex(SystemExit, 'Script incident recorded'):
                    history['main']()
                self.assertEqual(json.loads(path.read_bytes())['runs'][0]['scripts'], newer)

    def test_home_timeout(self):
        lines = ['page.waitForSelector: Timeout 30000ms exceeded.', 'Call log:',
                 """- waiting for locator('[data-home-snapshot-state="ready"]') to be visible""", '',
                 'at /repo/.github/scripts/test-immersive-latest-consistency.cjs:48:15 {',
                 "name: 'TimeoutError'", '##[error]Process completed with exit code 1.']
        def render(items):
            return '\n'.join('compare\tSTEP\t2026-12-24T20:34:31Z '+item for item in items)
        parse = history['home_timeout']
        self.assertTrue(parse(render(lines)))
        self.assertFalse(parse('unrelated'))
        for invalid in [lines[:-1], lines+lines, lines+['BKL050_SCRIPT_GET {}'],
                        [s.replace('ready', 'other') for s in lines],
                        [s.replace('latest-consistency', 'other') for s in lines]]:
            with self.assertRaises(ValueError):
                parse(render(invalid))

    def test_legacy_script_assertion(self):
        lines = ['AssertionError [ERR_ASSERTION]: javascripts/latest-observation.js', '503 !== 200',
                 'at /repo/.github/scripts/test-immersive-latest-consistency.cjs:39:15 {',
                 'generatedMessage: false,', "code: 'ERR_ASSERTION',", 'actual: 503,', 'expected: 200,',
                 "operator: 'strictEqual',", "diff: 'simple'", '}']
        text = '\n'.join('compare\tSTEP\t2026-12-24T12:36:16Z '+s for s in lines)
        parse = history['extract_scripts']
        self.assertEqual(parse(text), [dict(path=history['SCRIPTS'][1], status=503, outcome='http_error',
                                            source='legacy_assertion')])
        for bad in [text[:-1], text+'\n'+text, text.replace('actual: 503', 'actual: 504'),
                    text.replace('latest-observation.js','unknown.js'), text.replace('503','200'),
                    text.replace('test-immersive-latest-consistency','other')]:
            with self.assertRaises(ValueError):
                parse(bad)

    def test_summary(self):
        rows = [dict(fixture()[0], sample_at=f'2026-12-20T09:{i:02d}:00+00:00', elapsed_ms=i)
                for i in [*range(19), 30]]
        result = history['summary'](rows[::-1])
        self.assertEqual((result['median_ms'], result['p95_ms'], result['max_ms']), (9.5, 18, 30))
        self.assertEqual(result['longest_gap_s'], 720)
        self.assertEqual(result['headers']['hsts'], 20)
        with self.assertRaises(ValueError):
            history['summary'](rows+rows)


if __name__ == '__main__':
    unittest.main()
