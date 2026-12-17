"""Reconcile the verified M20 catalogued Trifid footprint and photometry without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '9b4c4f296c42fb2a67dfda024a5283ac1eca9a09'
STUDY = 'ea1d7cf719f98f09033d25c93ca67dfcb16a6dd1'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v405-Copertura-Filtro-M20-20261209.zip',
                  '3f94a97e90abd80bbe734725c3c8705daa53db200156766594f62d02bc16b58c')
STUDY_ARCHIVE = ('BKL046-ZTF-Trifida-Fotometria-Centro-20261209.zip',
                 'f83e9f4892951626b8a68e9c454739abe49134dc24a1b82a7cd196b2bee90877')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v405/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v405.json', 'rendiconto-v405.json')]
    jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-fotometria-centro-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    result = study['result']
    folds = result['comparison']['folds']
    historical = study['historicalFieldExposuresExcludingTrueCentre']
    if (study['scientificClosure'] or study['nativeExecutions'] or len(set(historical)) != 4
            or not 1.87 < study['historicalCentreDistanceDegrees'] < 1.88
            or result['state'] != 'COMPLETE' or result['pairedStars'] != 31
            or [row['commonPhotometricTest'] for row in folds] != [7,11]):
        raise ValueError('Unexpected Trifid scope or values')
    for fold in folds:
        metrics = fold['statistics']
        empirical, control = metrics['trainingMoments'], metrics['unconvolved']
        if not (empirical['flux']['3']['p90Abs'] < control['flux']['3']['p90Abs']
                and empirical['flux']['7']['p90Abs'] > control['flux']['7']['p90Abs']):
            raise ValueError('Trifid aperture result differs')
    correction = {'ledgerVersions': [403,404,405], 'archivedLabel': 'M20',
                  'actualScope': 'ZTF field 282 outside the catalogued Trifid centre',
                  'referenceIds': historical, 'priorDataRetained': True}
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'scopeCorrection': correction,
                'trifidTrial': result, 'nativeExecutions': 0, 'scientificClosure': False,
                'transferAcrossNightPairsVerified': False, 'absoluteFluxValidationStillOpen': True}
    targets = {'PSF_PIXEL/3', 'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV406=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV406' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V406', baseVersion=405,
                     parentSha256=sha(sources[0][1]), incrementV406=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V406', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV406=evidence))
    output.mkdir()
    (output / 'conoscenza-v406.json').write_bytes(kb)
    (output / 'rendiconto-v406.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
