"""Reconcile N11B background transfer between two distinct exposure pairs."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '869d73ec156ffe5fa6b2a8264c0e4fbf4db95a77'
STUDY = '3932c1860952954a7eac45130fca78303744cd92'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v438-Fondo-N11B-20261209.zip',
                  'deca603c92b2e3f498f64a205b3bfcc44b1a65731e1e551b7fa2b60e2cc07764')
STUDY_ARCHIVE = ('BKL046-N11B-Fondo-Coppie-Esposizioni-20261209.zip',
                 'c6dfe982d02c9db733246cc4b887a291876897e72287cb4c53351d900d34e975')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v438/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v438.json', 'rendiconto-v438.json')]
    jobs.append((STUDY, 'docs/project/bkl046-n11b-fondo-coppie-esposizioni-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    if (study['protocol'] != 'BKL046_N11B_EXPOSURE_PAIR_BACKGROUND_TRANSFER_V1'
            or study['gridApertures'] != 87 or not study['sameVisitsAndCommonDqSupport']
            or not study['nominalAreaReplayVerified'] or not study['separateExposurePairs']
            or not study['centerExcludedFromTraining'] or study['newIndependentVisits']
            or study['physicalBackgroundOriginDetermined'] or study['nativeExecutions'] or study['scientificClosure']):
        raise ValueError('Unexpected diffuse verification scope')
    expected = {(t,q,model) for t in (348,465) for q in range(4) for model in ('scale','offset','planeOffset')}
    for band, records in study['pairedBands'].items():
        rows = {(row['trainingExposureSeconds'],row['testQuadrant'],row['model']):row for row in records}
        if len(records) != len(expected) or set(rows) != expected or any(
                row['testExposureSeconds'] not in (348,465) or row['testExposureSeconds'] == key[0]
                for key,row in rows.items()):
            raise ValueError('Exposure-pair separation differs')
        for t in (348,465):
            plane,offset = [[rows[t,q,model]['rms'] for q in range(4)] for model in ('planeOffset','offset')]
            center = {model:abs(rows[t,0,model]['centerResidual']) for model in ('scale','offset','planeOffset')}
            if band == 'f660n':
                if not all(p < o for p,o in zip(plane,offset,strict=True)) or not center['scale'] == min(center.values()):
                    raise ValueError('F660N in-grid and external-center tradeoff differs')
            elif band != 'f658n' or sum(plane) <= sum(offset):
                raise ValueError('F658N control differs')
    if set(study['pairedBands']) != {'f658n','f660n'}:
        raise ValueError('Band coverage differs')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]],
                'n11bExposurePairBackgroundTransfer': study, 'newIndependentVisits': 0,
                'nativeExecutions': 0, 'scientificClosure': False}
    axes = [dict(row, additionalEvidenceV439=evidence) if row['id'] == 'DIFFUSE_BACKGROUND/2' else row for row in ledger['axes']]
    if sum('additionalEvidenceV439' in row for row in axes) != 1 or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V439', baseVersion=438,
                     parentSha256=sha(sources[0][1]), incrementV439=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V439', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV439=evidence))
    output.mkdir()
    (output / 'conoscenza-v439.json').write_bytes(kb)
    (output / 'rendiconto-v439.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
