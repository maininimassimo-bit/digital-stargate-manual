"""Reconcile the verified M20 observed PS1 pair in Trifid exposures without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '74b0c766caca07e74866ba2579d691335525dd11'
STUDY = '96e22b81af6793b5625fa1a8740146ec2a00c0aa'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v413-Ricerca-Compagna-Trifida-20261209.zip',
                  '686a32f5f2809245923ee9c25a956b26b65fd70ddc55ccecbe71cdd23f192d57')
STUDY_ARCHIVE = ('BKL046-ZTF-Trifida-Coppie-Osservate-20261209.zip',
                 '4f5461ea905f4f1aa7a797e43a09967d2e15a58d2c35666bf99406f520f5d5ba')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v413/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v413.json', 'rendiconto-v413.json')]
    jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-coppie-osservate-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    data = study['pairReports']
    if (study['nativeExecutions'] or study['scientificClosure'] or study['useSimulatedCompanions']
            or study['dualGaiaPS1Candidates'] != 0 or study['ps1PairCandidates'] != 1
            or study['secondaryGaiaConfirmed'] != 0 or [row['located'] for row in data] != [True,True,False,True]
            or any(row['state'] != 'EVALUATED' or not .22 < row['forcedFluxRatio'] < .34 for row in data)):
        raise ValueError('Unexpected observed stellar pair')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'observedPair': data,
                'samePairReobservedOnFourExposures': True, 'companionGaiaConfirmation': False,
                'primaryPositionsSupplied': True, 'empiricalPhysicalRecoveryStillOpen': True,
                'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'PSF_PIXEL/4', 'SATURATION_BLEND/2'}
    axes = [dict(row, additionalEvidenceV414=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV414' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V414', baseVersion=413,
                     parentSha256=sha(sources[0][1]), incrementV414=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V414', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV414=evidence))
    output.mkdir()
    (output / 'conoscenza-v414.json').write_bytes(kb)
    (output / 'rendiconto-v414.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
