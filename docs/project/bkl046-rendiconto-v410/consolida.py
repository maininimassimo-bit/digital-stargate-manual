"""Reconcile the verified M20 the Trifid sector-held-out PS1 aperture corrections without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '8b044f21aca0fcca28fcc29dc0434efe8f87eeaa'
STUDY = '5958e08ba1b9bfaf8a4e114ebd94efd239c3fc5d'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v409-ZeroPoint-Trifida-20261209.zip',
                  'd98b8666602fe3971c07c5207bcb8d2c045543af68fee7450feca308fbe75674')
STUDY_ARCHIVE = ('BKL046-ZTF-Trifida-Correzione-Apertura-20261209.zip',
                 'dde207b62220de6f67bde3c4827802e9ee43cb4850e95cebd508268503fd7b99')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v409/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v409.json', 'rendiconto-v409.json')]
    jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-correzione-apertura-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    for name in ('riscontro-per-epoca.json',):
        jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-correzione-apertura-20261209/'+name, STUDY_ARCHIVE, name))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, paired, single = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    if (paired['scientificClosure'] or single['scientificClosure'] or paired['nativeExecutions'] or single['nativeExecutions']
            or paired['independentAbsoluteFluxValidation'] or not paired['replayedFrozenPhotometry']
            or single['usesJointNightMask'] or not single['sameKernelAsFrozenComparisons']
            or single['fitAndHoldoutMinimum'] != 5 or single['ps1Matched'] != 30):
        raise ValueError('Unexpected PS1 comparison scope')
    if any(fold['epochs'] for pair in paired['pairs'] for fold in pair['folds']):
        raise ValueError('Joint night mask unexpectedly qualified')
    qualified = [entry for pair in single['pairs'] for epoch in pair for fold in epoch['folds'] for entry in fold['epochs']]
    if len(qualified) != 6 or any(
            row['recipes']['trainingMoments']['3']['after']['p90Abs'] >=
            row['recipes']['trainingMoments']['3']['before']['p90Abs'] or
            abs(row['recipes']['trainingMoments']['3']['after']['p90Abs'] -
                row['recipes']['unconvolved']['3']['after']['p90Abs']) >= .005 for row in qualified):
        raise ValueError('Unexpected aperture correction result')
    evidence = {'source': [row[2] for row in sources[2:]], 'predecessors': [row[2] for row in sources[:2]],
                'jointNightCalibrationAdequate': False, 'perExposureFoldsCalibrated': len(qualified),
                'ps1ReferenceTrial': single, 'nativeExecutions': 0, 'scientificClosure': False,
                'absoluteFluxValidationStillOpen': True}
    targets = {'PSF_PIXEL/3', 'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV410=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV410' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V410', baseVersion=409,
                     parentSha256=sha(sources[0][1]), incrementV410=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V410', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV410=evidence))
    output.mkdir()
    (output / 'conoscenza-v410.json').write_bytes(kb)
    (output / 'rendiconto-v410.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
