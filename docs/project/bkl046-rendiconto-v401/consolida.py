"""Reconcile the Orion scale-free aperture comparison into the BKL-046 knowledge ledger."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '51c77659da2619b9b5a742bde8378bb408d13cff'
STUDY = '7631c655f8545ffb851b59bddc670ac769063732'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v400-Controllo-CFA-M42-20261209.zip',
                  '1ecdd9871bf41101fbee61423f2a3dd793dd6f48ddce33f38b82e2fc470f1f09')
STUDY_ARCHIVE = ('BKL046-MARS-ZTF-Orion-Rapporto-Aperture-20261209.zip',
                 'd283ab23018326352c70f0f892431b54896451f09cdb84bd9be480a1d048e63a')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v400/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v400.json', 'rendiconto-v400.json')]
    jobs.append((STUDY, 'docs/project/bkl046-mars-ztf-orion-rapporto-aperture-20261209/riscontro.json', STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    folds = study['folds']
    if (study['scientificClosure'] or study['nativeExecutions'] or not study['commonMultiplicativeScaleCancels'] or
            not study['preservedFrozenPhotometryAndPSF'] or [row['stars'] for row in folds] != [57, 47]):
        raise ValueError('Unexpected Orion scale-free aperture result')
    header = [comparison for fold in folds for comparison in fold['comparedWithTrainingMoments']
              if comparison['control'] == 'header']
    if len(header) != 2 or sum(row['reductions'] for item in header for row in item['leaveOneSectorOutByPair']) != 32:
        raise ValueError('Unexpected Orion sector sensitivity')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]],
                'folds': folds, 'commonMultiplicativeScaleCancels': True, 'absoluteFluxValidationStillOpen': True,
                'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'PSF_PIXEL/3', 'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV401=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV401' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V401', baseVersion=400,
                     parentSha256=sha(sources[0][1]), incrementV401=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V401', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV401=evidence))
    output.mkdir()
    (output / 'conoscenza-v401.json').write_bytes(kb)
    (output / 'rendiconto-v401.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
