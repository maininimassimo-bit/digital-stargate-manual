"""Reconcile the verified M20 known-centre source blending on Trifid exposures without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '85c43ee96e4e940e07830a5f0796a61dd92b0eef'
STUDY = '09781488c03278114600d3110100d0c550c9dc03'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v411-Trasferimento-Trifida-20261209.zip',
                  'd4ad7832c22a75fb0122d903bea3d4f4e560aefe79edce50be8315faa131fab5')
STUDY_ARCHIVE = ('BKL046-ZTF-Trifida-Sovrapposizioni-20261209.zip',
                 '38081d3402492a627b27bc118f049dd47d4438127ffdfd2a76d826df661c0555')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v411/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v411.json', 'rendiconto-v411.json')]
    jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-sovrapposizioni-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    data = study['aggregate']
    by_epoch = study['byEpoch']
    if (study['nativeExecutions'] or study['scientificClosure'] or not study['nonblindForcedFit']
            or not study['spatialTrainAndTestDisjoint'] or not study['negativeControlsOnUninjectedIdenticalImages']
            or not study['actualImageAndMask'] or len(by_epoch) != 4 or len(data) != 9
            or study['gridCount'] != 1872 or sum(len(row['cases']) for row in by_epoch) != study['gridCount']):
        raise ValueError('Unexpected physical-image blend scope')
    weak = [row for row in data if row['injectedPrimaryRatio'] == .2]
    if [row['separationPixel'] for row in weak] != [1.25,2.,3.5] or not all(row['n']==208 for row in weak):
        raise ValueError('Unexpected known-centre blend grid')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'blendSummary': data,
                'perEpoch': [{key:value for key,value in row.items() if key != 'cases'} for row in by_epoch],
                'actualImagesSyntheticCompanions': True, 'knownCentres': True, 'physicalRecoveryStillOpen': True,
                'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'PSF_PIXEL/4', 'SATURATION_BLEND/2'}
    axes = [dict(row, additionalEvidenceV412=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV412' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V412', baseVersion=411,
                     parentSha256=sha(sources[0][1]), incrementV412=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V412', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV412=evidence))
    output.mkdir()
    (output / 'conoscenza-v412.json').write_bytes(kb)
    (output / 'rendiconto-v412.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
