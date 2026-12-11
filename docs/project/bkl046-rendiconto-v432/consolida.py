"""Reconcile the cross-field detector contrast with the canonical ledger."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = 'feaa5c56f8d72f764a681ff4a33f390a6a82f524'
STUDY = '256898de1eb867318bb3d080f26ecb76b5fe18da'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v431-Cielo-Sensore-M51-20261209.zip',
                  'dd8f1201edfd17cfc7159e346ace87f40b643021ed3ddc0cb78daccdfe1ab653')
STUDY_ARCHIVE = ('BKL046-M51-Leo-Impronta-Sensore-20261209.zip',
                 '071a06d8f83fdf0f4ad3b03f0a7710c2cc33e283229ba6749237014046681d8c')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v431/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v431.json', 'rendiconto-v431.json')]
    jobs.append((STUDY, 'docs/project/docs/project/bkl046-m51-leo-impronta-sensore-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    if (study['protocol'] != 'BKL046_DISJOINT_FIELD_FIXED_SENSOR_V1'
            or study['nativeExecutions'] or study['scientificClosure'] or study['instrumentAttribution']
            or not study['integerCfaSampling'] or not study['sameLeoTripletReused'] or study['nightCount'] != 1
            or study['rawFrameCount'] != 9 or len(set(study['rawSha256'])) != 9
            or study['offsetsNativeXY'] != [[0,0],[-32,0],[32,0],[0,-32],[0,32]]):
        raise ValueError('Unexpected cross-field scope')
    cases = {(group, channel): row for group, channels in study['cases'].items() for channel,row in channels.items()}
    if set(cases) != {(group, channel) for group in ('adjacent','sparse') for channel in ('red','blue')}:
        raise ValueError('Unexpected cohort/channel set')
    for (group, channel), row in cases.items():
        if not 248 <= row['commonPositions'] <= 266 or set(row['blocks']) != {'2','3'}:
            raise ValueError(f'Unexpected common sample for {group} {channel}')
        for result in row['blocks'].values():
            lo, median, hi = result['interval']
            if not (lo < median < hi and (lo > 0 if channel == 'red' else lo < 0 < hi)):
                raise ValueError(f'Interval does not match the reported result for {group} {channel}')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]],
                'fixedDetectorCrossFieldCorrelation': study, 'newRawAcquisitions': 0,
                'nativeExecutions': 0, 'scientificClosure': False}
    axes = [dict(row, additionalEvidenceV432=evidence) if row['id'] == 'NOISE_FLUX/3' else row for row in ledger['axes']]
    if sum('additionalEvidenceV432' in row for row in axes) != 1 or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V432', baseVersion=431,
                     parentSha256=sha(sources[0][1]), incrementV432=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V432', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV432=evidence))
    output.mkdir()
    (output / 'conoscenza-v432.json').write_bytes(kb)
    (output / 'rendiconto-v432.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
