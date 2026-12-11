"""Reconcile the verified M20 wider-kernel diagnostic without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '2fce3cefc3110aed976d5741b4541ced8875eb7b'
STUDY = 'c7ca9fac58a9693f8df50f9490b3a82f3c1fd17d'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v402-Trasferimento-Orion-20261209.zip',
                  '29df132279c823fb8241e920118472329f16f1e5930988c935e57669cc6a9f48')
STUDY_ARCHIVE = ('BKL046-MARS-ZTF-M20-Kernel-Esteso-20261209.zip',
                 'ada012b9098efef94c85bdf856fbd4fd4bf2194a9bef3580bf1024bb613552dc')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v402/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v402.json', 'rendiconto-v402.json')]
    jobs.append((STUDY, 'docs/project/bkl046-mars-ztf-m20-kernel-esteso-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    [field] = study['fields']
    pairs = field['pairs']
    counts = [[row['photometricHoldout'] for row in pair['newFolds']] for pair in pairs]
    if (study['scientificClosure'] or study['nativeExecutions'] or study['guardRadiusPixels'] != 2 or
            field['field'] != 'M20' or counts != [[0, 2], [0, 1]] or
            not pairs[1]['fitsFiveTapDomain'] or
            any(row['adequateForFrozenPhotometry'] for pair in pairs for row in pair['newFolds'])):
        raise ValueError('Unexpected trial scope or values')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'pairs': pairs,
                'transferAcrossFieldsVerified': False, 'absoluteFluxValidationStillOpen': True,
                'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'PSF_PIXEL/3', 'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV403=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV403' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V403', baseVersion=402,
                     parentSha256=sha(sources[0][1]), incrementV403=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V403', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV403=evidence))
    output.mkdir()
    (output / 'conoscenza-v403.json').write_bytes(kb)
    (output / 'rendiconto-v403.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
