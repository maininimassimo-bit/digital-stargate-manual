"""Reconcile the verified cross-night comparison without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = 'a7bf81eb6e6c9db988021352a6a42aba55e28537'
STUDY = 'd6360e46955b5474b1978e8d3657e3d0a8203ab6'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v401-Aperture-Orion-20261209.zip',
                  '1d4039430e66ef23d1effb8d16896c3cdcf2da77ee19774392dc317fad4fc260')
STUDY_ARCHIVE = ('BKL046-MARS-ZTF-Orion-Trasferimento-Aperture-20261209.zip',
                 '62d893b9bbf987acd4663baf9f9898ea6ccc63166c286d7d95d229647e358bd6')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v401/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v401.json', 'rendiconto-v401.json')]
    jobs.append((STUDY, 'docs/project/bkl046-mars-ztf-orion-trasferimento-aperture-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    folds = study['folds']
    tradeoffs = [row['starLevelTradeoff'][0]['growthReducedButAtLeastOneFluxErrorIncreased'] for row in folds]
    if (study['scientificClosure'] or study['nativeExecutions'] or study['targetUsedForRecipeSelection']
            or study['absoluteFluxValidation'] or not study['frozenReplayVerified']
            or [row['stars'] for row in folds] != [57,47] or tradeoffs != [51,41]):
        raise ValueError('Unexpected trial scope or values')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'folds': folds,
                'photometricTradeoffsOnFirstPair': tradeoffs, 'absoluteFluxValidationStillOpen': True,
                'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'PSF_PIXEL/3', 'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV402=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV402' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V402', baseVersion=401,
                     parentSha256=sha(sources[0][1]), incrementV402=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V402', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV402=evidence))
    output.mkdir()
    (output / 'conoscenza-v402.json').write_bytes(kb)
    (output / 'rendiconto-v402.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
