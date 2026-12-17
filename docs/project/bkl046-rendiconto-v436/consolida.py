"""Reconcile measured subpixel geometry and conditional registration sensitivity."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '4ba9b4f6e5afbd6503fcb73ef63ea938f188fb39'
STUDY = '8f64ba0c9c50740be4f09fa7de2ca8ea9c06ea54'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v435-Codici-Estremi-20261209.zip',
                  '13a665bd0d6ddc39745de66e485720491caf7274f7da2b8d8db71a3ca7d78662')
STUDY_ARCHIVE = ('BKL046-CFA-Dither-Gaia-20261209.zip',
                 'e2b61134f8baad5f0cad27147503498a122eb3dc5dc9bd0a4d6f20f085303706')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v435/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v435.json', 'rendiconto-v435.json')]
    jobs.append((STUDY, 'docs/project/bkl046-cfa-dither-gaia-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    if (study['protocol'] != 'BKL046_MEASURED_CFA_DITHER_PHASE_SENSITIVITY_V1'
            or study['minimumDistanceNativePx'] != .5 or study['samePhasePeriodNativePx'] != 2
            or study['simultaneousConfidenceClaim']
            or study['nativeExecutions'] or study['scientificClosure']):
        raise ValueError('Unexpected phase separation scope')
    expected = {'leoHeldOut':(53,24,23,[6,4,0]),'m51AdjacentCentralGrid':(315,230,None,[0,315,0])}
    if set(study['results']) != set(expected):
        raise ValueError('Unexpected registration datasets')
    for label,(n,predicted,measured,stress) in expected.items():
        row = study['results'][label]
        if ([pair['pair'] for pair in row['pairs']] != [[1,2],[1,3],[2,3]]
                or any(pair['points'] != n for pair in row['pairs'])
                or [pair['underCombinedP90Radius'] for pair in row['pairs']] != stress
                or row['allThreePairsPredictedSeparated'] != predicted
                or row['allThreePairsMeasuredSeparated'] != measured
                or row['allThreePairsUnderCombinedP90Radius'] != 0):
            raise ValueError(f'Unexpected phase separation coverage for {label}')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]],
                'cfaDitherPhaseRegistrationSensitivity': study, 'matchedNativeScaleVerified': False,
                'nativeExecutions': 0, 'scientificClosure': False}
    axes = [dict(row, additionalEvidenceV436=evidence) if row['id'] == 'CFA_DITHER_DRIZZLE/2' else row for row in ledger['axes']]
    if sum('additionalEvidenceV436' in row for row in axes) != 1 or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V436', baseVersion=435,
                     parentSha256=sha(sources[0][1]), incrementV436=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V436', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV436=evidence))
    output.mkdir()
    (output / 'conoscenza-v436.json').write_bytes(kb)
    (output / 'rendiconto-v436.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
