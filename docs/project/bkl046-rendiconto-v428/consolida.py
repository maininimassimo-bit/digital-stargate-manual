"""Reconcile the verified Trifid aperture concentration study into BKL-046."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = 'c23df2ce7b4a48b9ee2d410adba481e4b7134c8c'
STUDY = '5ae3e7207da03869b39e13172e278c0234825234'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v427-Covarianza-Leone-20261209.zip',
                  '71603f4ea2d690959dd43365ea53bbb855c02e75aa57e3c14309a9c4155b4737')
STUDY_ARCHIVE = ('BKL046-ZTF-Trifida-Concentrazione-Tre-Coppie-20261209.zip',
                 '36e346609832f086926b02c1301141e8531bef2b1d39bdb6f38c9494da9b6283')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v427/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v427.json', 'rendiconto-v427.json')]
    jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-concentrazione-tre-coppie-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    pairs = study['pairs']
    if (study['nativeExecutions'] or study['newExposures'] or study['scientificClosure'] or study['absoluteFluxValidation']
            or not study['publishedPhotometryReproduced'] or not study['headerTermsCancel']
            or study['nights'] != 6 or study['sameMatchedStars'] != 6 or len(pairs) != 3):
        raise ValueError('Unexpected Trifid concentration scope')
    if not all(row['empiricalMinusUnconvolvedP90Mag'] < 0 and row['leaveOneStarOutReductions'] == 6 for row in pairs):
        raise ValueError('Omission outcomes differ')
    recipes = [row['metrics'] for row in pairs]
    if (sum(row['header']['p90AbsMag'] < row['trainingMoments']['p90AbsMag'] for row in recipes) != 2 or
            sum(row['trainingMoments']['p90AbsAfterPairTransferMag'] >
                row['trainingMoments']['p90AbsMag'] for row in recipes) != 2):
        raise ValueError('Held-out transfer outcomes differ')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]],
                'ztfTrifidApertureConcentration': study, 'independentNewExposures': 0,
                'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'PSF_PIXEL/3', 'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV428=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV428' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V428', baseVersion=427,
                     parentSha256=sha(sources[0][1]), incrementV428=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V428', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV428=evidence))
    output.mkdir()
    (output / 'conoscenza-v428.json').write_bytes(kb)
    (output / 'rendiconto-v428.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
