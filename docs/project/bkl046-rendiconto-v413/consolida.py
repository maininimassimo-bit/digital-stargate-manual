"""Reconcile the verified M20 unknown companion localization on Trifid exposures without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = 'eacfc1d801b0545c49c01d3a182a4f47937490ff'
STUDY = '349d1696cb15be05934519062920c2ca5380baf5'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v412-Sovrapposizioni-Trifida-20261209.zip',
                  '58f24dfb25f9889f3fc52833f50d6c73f986f3f98ff81d50804b2bda9b629c8e')
STUDY_ARCHIVE = ('BKL046-ZTF-Trifida-Ricerca-Compagna-20261209.zip',
                 '5b63ce91badc663f3940f05d68ea3ff336a1b8b94ce5689304132a37c2a0650f')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v412/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v412.json', 'rendiconto-v412.json')]
    jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-ricerca-compagna-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    data = study['aggregate']
    weak = [row for row in data if row['injectedPrimaryRatio'] == .2]
    if (study['nativeExecutions'] or study['scientificClosure'] or study['companionPositionKnownDuringSearch']
            or not study['primaryPositionKnown'] or not study['thresholdCalibratedLeaveOneTrainingStarOut']
            or not study['spatialTrainAndTestDisjoint'] or study['totalInjections'] != 1872
            or study['noInjectionControls'] != 104 or study['falseAlarms'] != 10
            or [row['correctlyLocated'] for row in weak] != [46,57,29]):
        raise ValueError('Unexpected unknown-location blend comparison')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'searchSummary': data,
                'noInjectionControls': study['noInjectionControls'], 'falseAlarms': study['falseAlarms'],
                'sameExposureAndStarSamplesReusedAcrossDirections': True,
                'primaryPositionsSupplied': True, 'empiricalPhysicalRecoveryStillOpen': True,
                'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'PSF_PIXEL/4', 'SATURATION_BLEND/2'}
    axes = [dict(row, additionalEvidenceV413=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV413' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V413', baseVersion=412,
                     parentSha256=sha(sources[0][1]), incrementV413=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V413', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV413=evidence))
    output.mkdir()
    (output / 'conoscenza-v413.json').write_bytes(kb)
    (output / 'rendiconto-v413.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
