"""Trace July dashboard values in a full Git checkout. Never write historical files."""
import csv
import hashlib
import io
import json
import subprocess
from datetime import datetime
from decimal import Decimal as D

ARCHIVE = '8669bb4415186faf59a482598dfb4e604e8eb307'
BASE = 'bfb76a35e343c40a23da6877c2f815656627347b'
CHANGE = '86abe14836e9b39b6c4884a4e4aedf0ee550b73e'
REVIEW = '4765cbe41bfc9f4f466e75ca15ca3f414523257c'
CURRENT = '828e90509d2777672dc1abf5ae12d82037383e56'
CSV = 'data/analytics/history/sessions.csv'
RECEIPT = 'docs/project/evidence/SESSION-NIGHT-RECONCILIATION-2026-10-18.json'


def git(*args):
    return subprocess.check_output(['git', *args])


def blob(ref, path):
    return git('show', ref + ':' + path)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def july(ref):
    rows = csv.DictReader(io.StringIO(blob(ref, CSV).decode('utf-8-sig')))
    result = {}
    for row in rows:
        key = row['session_id']
        if key.startswith('2026-07'):
            if key in result:
                raise ValueError('Duplicate session')
            result[key] = tuple(D(row[k]) for k in (
                'light_completed', 'integration_hours', 'duration_hours', 'rms_total_arcsec'))
    return result


def require(ok, message):
    if not ok:
        raise ValueError(message)


def main():
    old, new = july(ARCHIVE), july(CURRENT)
    require(old.keys() == new.keys() and len(old) == 3, 'July session identity')
    require(july(BASE) == old and july(CHANGE) == new and july(REVIEW) == new, 'Transition')
    require(git('rev-parse', CHANGE + '^').decode().strip() == BASE, 'Parent')
    receipt = json.loads(blob(REVIEW, RECEIPT))
    require(blob(CURRENT, RECEIPT) == blob(REVIEW, RECEIPT), 'Receipt drift')
    require(receipt['method'] == 'DSG-MANIFEST-LIGHT-1.0', 'Method')
    require(len({x['path'] for x in receipt['rawFiles']}) == 188, 'RAW inventory')
    require(len({x['sessionId'] for x in receipt['records']}) == 27, 'Session inventory')
    require(not git('diff', '--name-only', BASE, REVIEW, '--',
                    'data/sessions/*/*/*/manifest.json', 'data/sessions/*/*/*/raw/**'), 'Source changes')
    for raw in receipt['rawFiles']:
        require(digest(blob(REVIEW, raw['path'])) == raw['sha256'], 'Receipt RAW hash')
    require(len(receipt['records']) == 27 and len(receipt['rawFiles']) == 188, 'Duplicate entries')
    sessions = []
    for record in receipt['records']:
        key = record['sessionId']
        scope = record['acquisitionScope']
        manifest = scope['manifest_path']
        path = manifest.removesuffix('manifest.json') + 'normalized/session-metrics.json'
        require(digest(blob(BASE, path)) == record['beforeSha256'], 'Before hash')
        data = blob(REVIEW, path)
        require(digest(data) != record['afterSha256'], 'Expected historical byte difference')
        crlf = data.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
        require(digest(crlf) == record['afterSha256'], 'Historical CRLF reconstruction')
        if key not in old:
            continue
        require(digest(blob(REVIEW, manifest)) == scope['manifest_sha256'], 'Manifest')
        require(json.loads(data)['nina']['acquisition_scope'] == scope, 'Window')
        for field, values in [('before', old), ('after', new)]:
            k = record[field]
            completed, hours, duration, rms = values[key]
            require(completed == k['lightCompleted'] and duration == 13, 'Count or duration')
            require(hours == round(D(str(k['integrationSeconds'])) / 3600, 4), 'Hours')
            require(rms == round(D(str(k['rmsTotalArcsec'])), 3), 'RMS')
        window = datetime.fromisoformat(scope['end_local']) - datetime.fromisoformat(scope['start_local'])
        sessions.append(dict(session=key, beforeCompleted=int(old[key][0]), afterCompleted=int(new[key][0]),
                             beforeHours=str(old[key][1]), afterHours=str(new[key][1]),
                             beforeRms=str(old[key][3]), afterRms=str(new[key][3]),
                             excludedStarts=scope['excluded_light_starts'], manifestHours=window.total_seconds()/3600,
                             csvHours=int(new[key][2])))

    def totals(rows):
        completed, integration, duration, rms = map(sum, zip(*rows.values()))
        return dict(completed=int(completed), hours=str(integration), durationHours=int(duration),
                    efficiencyPercent=str(round(100*integration/duration, 1)), meanRms=str(round(rms/len(rows), 2)))

    require(len(sessions) == 3, 'Missing July receipt')
    print(json.dumps(dict(archive=ARCHIVE, before=BASE, change=CHANGE, receipt=REVIEW, current=CURRENT,
                          scope='October receipt, not exact integrity against the original RAW manifests',
                          receiptRawExact=188, normalizedBeforeExact=27, normalizedAfterExact=0,
                          normalizedAfterCRLF=27, sessions=sessions, historical=totals(old),
                          consolidated=totals(new)), indent=2))


if __name__ == '__main__':
    main()
