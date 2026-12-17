"""Reconcile the M51 subpixel experiment into the BKL-046 knowledge ledger."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = 'cac53cb83b933441cb3aad1481812fc658004836'
STUDY = 'a86075f7e2881fdeace8ca8fc99da975230a05fe'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v397-Rumore-Stellare-20261209.zip',
                  '8c1d5a75e4c4cb3a209931ec39b04134cfb8b5c019310a61504784291df9be20')
STUDY_ARCHIVE = ('BKL046-M51-Parita-Sottopixel-20261209.zip',
                 '0ee7f3c4217a56427bd973b193552065e39c9667458292d56ec514a9ff976071')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v397/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v397.json', 'rendiconto-v397.json')]
    jobs.append((STUDY, 'docs/project/bkl046-m51-parita-sottopixel-20261209/riscontro.json', STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    phase = study['heldOutPhaseModel']
    bounds = phase['pairedHoldoutBootstrap95Mag2']
    if (study['scientificClosure'] or study['nativeExecutions'] or not study['nominalReportReplayed'] or
            len(study['cases']) != 8 or any(row['statuses'] != {'MEASURED': 87} for row in study['cases']) or
            not bounds[0] < 0 < bounds[1] or phase['pairedMeanSquaredDeltaMag2'] <= 0):
        raise ValueError('Unexpected subpixel holdout result')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]],
                'perturbations': study['cases'], 'heldOutPhaseModel': phase,
                'sameThreeExposures': True, 'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'CFA_DITHER_DRIZZLE/1', 'NOISE_FLUX/1'}
    axes = [dict(row, additionalEvidenceV398=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV398' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V398', baseVersion=397,
                     parentSha256=sha(sources[0][1]), incrementV398=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V398', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV398=evidence))
    output.mkdir()
    (output / 'conoscenza-v398.json').write_bytes(kb)
    (output / 'rendiconto-v398.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
