"""Reconcile the adjacent M51 triplet and keep the independent-night requirement open."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from math import log
from pathlib import Path
import runpy
import sys


PARENT = '1a9e0e2c240a8de7abaf242b185c75a55080e2c0'
STUDY = '235b6ed17e2ea5fd766a3cc5edf9206d3d6cc97e'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v429-Trasferimento-Campi-ZTF-20261209.zip',
                  'f79e9667a4fba6127b027ea91441ade9df9a23a10101ad4c87cb01e6d09652bd')
STUDY_ARCHIVE = ('BKL046-M51-RAW-Adiacenti-20261209.zip',
                 'd9fec4eedb1b8d13602f21ffb04e40464bdb10fcdd2ed6aa24cfa185d82be210')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v429/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v429.json', 'rendiconto-v429.json')]
    jobs.extend((STUDY, f'docs/project/bkl046-m51-raw-adiacenti-20261209/{name}', STUDY_ARCHIVE, name)
                for name in ('riscontro.json', 'covarianza.json', 'archivio-raw.json'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, acquisition, study, archive = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    if (study['nativeExecutions'] or study['scientificClosure'] or not study['sameNightAsSparseTriplet']
            or not study['sameFieldAsSparseTriplet'] or study['frameSpacingSeconds'] != 50 or study['rawExposures'] != 3
            or acquisition['newRawFrames'] != 3 or len({row['sha256'] for row in acquisition['samples']}) != 3
            or archive['copies'] != 2):
        raise ValueError('Unexpected adjacent-triplet scope')
    channels = study['channels']
    if (channels['red']['probes'],channels['blue']['probes']) != (308,305):
        raise ValueError('Blank aperture count differs')
    tests = [row for band in channels.values() for row in band['quadrants']]
    local, imported = 'fromAdjacentOtherQuadrants', 'fromSparseSameNightTriplet'
    def improvements(model):
        return sum(abs(log(row['metrics'][model]['robustStd'])) <
                   abs(log(row['metrics']['independentExposures']['robustStd'])) for row in tests)
    if (improvements(local),improvements(imported)) != (6,4):
        raise ValueError('Covariance effects differ')
    if any(interval['quantile025_50_975'][0] <= 0
           for model in (local,imported) for interval in channels['blue']['quadrants'][0]['bootstrap'][model].values()):
        raise ValueError('First blue quadrant interval differs')
    evidence = {'source': sources[3][2], 'rawAcquisitionSource': sources[2][2], 'rawArchiveSource': sources[4][2],
                'predecessors': [row[2] for row in sources[:2]], 'm51AdjacentTripletCovariance': study,
                'additionalDistinctRawFrames': 3, 'independentNewNights': 0, 'nativeExecutions': 0, 'scientificClosure': False}
    axes = [dict(row, additionalEvidenceV430=evidence) if row['id'] == 'NOISE_FLUX/3' else row for row in ledger['axes']]
    if sum('additionalEvidenceV430' in row for row in axes) != 1 or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V430', baseVersion=429,
                     parentSha256=sha(sources[0][1]), incrementV430=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V430', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV430=evidence))
    output.mkdir()
    (output / 'conoscenza-v430.json').write_bytes(kb)
    (output / 'rendiconto-v430.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
