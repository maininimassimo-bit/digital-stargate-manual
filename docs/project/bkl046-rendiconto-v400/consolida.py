"""Reconcile the M42 external phase-transfer control into the BKL-046 knowledge ledger."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = 'bf17331d3be482a325b8d4d5e0f62ac74359a53c'
STUDY = '3777e60d71f00b0d5466fafedf74e73146d4e363'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v399-Fase-CFA-M51-Leo-20261209.zip',
                  'ec394bcafcdf2e6808fb0dd3a5ebe62f01220d66e65abd6e1e173d247fcc1b26')
STUDY_ARCHIVE = ('BKL046-M42-Fase-CFA-Notte-Diversa-20261209.zip',
                 '107e7748dd0c002710a4277db8bf7383915bff75a74ce90f8a6b2f30dcd5b33a')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v399/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v399.json', 'rendiconto-v399.json')]
    jobs.append((STUDY, 'docs/project/bkl046-m42-fase-cfa-notte-diversa-20261209/riscontro.json', STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    phase = study['phaseTransfer']
    blocks = study['eightPoseBlockSensitivityOnly']
    bounds = phase['pairedHoldoutBootstrap95Mag2']
    if (study['scientificClosure'] or study['nativeExecutions'] or study['measurementStatuses'] != {'MEASURED': 704} or
            len(blocks) != 2 or phase['pairedMeanSquaredDeltaMag2'] <= 0 or not bounds[0] < 0 < bounds[1] or
            blocks[0]['pairedHoldoutBootstrap95Mag2'][0] <= 0):
        raise ValueError('Unexpected external camera control result')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]],
                'differentCameraAndNight': True, 'phaseTransfer': phase, 'eightPoseBlockSensitivity': blocks,
                'matchedInstrumentIndependentNightStillOpen': True, 'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'CFA_DITHER_DRIZZLE/1', 'NOISE_FLUX/1'}
    axes = [dict(row, additionalEvidenceV400=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV400' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V400', baseVersion=399,
                     parentSha256=sha(sources[0][1]), incrementV400=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V400', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV400=evidence))
    output.mkdir()
    (output / 'conoscenza-v400.json').write_bytes(kb)
    (output / 'rendiconto-v400.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
