"""Reconcile the M51 to Leo phase-transfer experiment into the BKL-046 knowledge ledger."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = 'cfdc2a65a174369ee39a664436653e90615a2d45'
STUDY = '2012aa4449b5d2a5989e48c5e1c626bc5412c65d'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v398-Parita-Sottopixel-20261209.zip',
                  '529440a1beaf149382feb9aa9340ab54e4ad05704fc8dd38d25875c8af838aa4')
STUDY_ARCHIVE = ('BKL046-Leo-Parita-Sottopixel-20261209.zip',
                 '1586e84febeec351eab807a8159b03ace43b35f47b2129df541d4e8871f92518')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v398/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v398.json', 'rendiconto-v398.json')]
    jobs.append((STUDY, 'docs/project/bkl046-leo-parita-sottopixel-20261209/riscontro.json', STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    phase = study['phaseTransfer']
    reversal = study['reversedLeoOffsetSplitSensitivityOnly']
    bounds = reversal['pairedHoldoutBootstrap95Mag2']
    if (study['scientificClosure'] or study['nativeExecutions'] or study['nominalMeasurementsReplayed'] != 150 or
            len(study['cases']) != 8 or any(pose['measured'] != 50 for row in study['cases'] for pose in row['byFrame']) or
            phase['pairedHoldoutBootstrap95Mag2'][1] >= 0 or not bounds[0] < 0 < bounds[1]):
        raise ValueError('Unexpected independent field result')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]],
                'perturbations': study['cases'], 'phaseTransfer': phase, 'reversedSplitSensitivity': reversal,
                'independentRawFieldSameNominalNight': True, 'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'CFA_DITHER_DRIZZLE/1', 'NOISE_FLUX/1'}
    axes = [dict(row, additionalEvidenceV399=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV399' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V399', baseVersion=398,
                     parentSha256=sha(sources[0][1]), incrementV399=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V399', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV399=evidence))
    output.mkdir()
    (output / 'conoscenza-v399.json').write_bytes(kb)
    (output / 'rendiconto-v399.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
