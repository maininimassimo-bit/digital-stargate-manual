"""Reconcile the archived dark control without promoting instrument attribution."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '1b8fa7d526e3c733ea5583ba61ddba677cf0a889'
STUDY = 'd79862ca14817183b82f790cb6c9032b6bf4442e'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v433-Replica-Impronta-Sensore-20261209.zip',
                  '1d0c613b2e4b4712d873d4b395d6e23437dface9d7adf4c2336cb88e8cb3ae60')
STUDY_ARCHIVE = ('BKL046-M51-Leo-Impronta-Dark-20261209.zip',
                 'c99cb48a154f59d77a7c3a55bd95cf0e448706cf19a27ebae40d49abe95dd6e5')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v433/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v433.json', 'rendiconto-v433.json')]
    jobs.append((STUDY, 'docs/project/bkl046-m51-leo-impronta-dark-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    if (study['protocol'] != 'BKL046_FIXED_SENSOR_DARK_CONTROL_V1' or not study['sameDarkTripletReused']
            or study['darkMatchingTemperatureVerified'] or study['instrumentAttribution']
            or study['nativeExecutions'] or study['scientificClosure']):
        raise ValueError('Unexpected dark control scope')
    cases = study['cases']
    if set(cases) != {'adjacent','sparse','leoOriginal','m51Holdout','leoHoldout','darkSelfControl'}:
        raise ValueError('Unexpected comparisons')
    groups = study['inputSha256']
    if (set(groups) != (set(cases) - {'darkSelfControl'}) | {'dark'}
            or any(len(group) != 3 for group in groups.values())
            or len({pin for group in groups.values() for pin in group}) != 18):
        raise ValueError('Unexpected frame inventory')
    positive = set()
    for comparison, bands in cases.items():
        if set(bands) != {'red','blue'}:
            raise ValueError('Unexpected channels')
        for band, row in bands.items():
            blocks = row['blocks']
            if set(blocks) != {'2','3'} or not 285 <= row['commonPositions'] <= 315:
                raise ValueError('Unexpected spatial sample')
            limits = [result['interval'] for result in blocks.values()]
            if any(not lo < median < hi for lo,median,hi in limits):
                raise ValueError('Invalid interval')
            if comparison == 'darkSelfControl' and any(not lo < 0 < hi for lo,_,hi in limits):
                raise ValueError('Dark self-control scope differs')
            if all(lo > 0 for lo,_,_ in limits):
                positive.add((comparison, band))
    if positive != {('adjacent','blue'),('leoOriginal','red'),('m51Holdout','red')}:
        raise ValueError('Positive contrasts differ')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]],
                'fixedDetectorDarkControl': study, 'crossCheckSupportsAttribution': False,
                'nativeExecutions': 0, 'scientificClosure': False}
    axes = [dict(row, additionalEvidenceV434=evidence) if row['id'] == 'NOISE_FLUX/3' else row for row in ledger['axes']]
    if sum('additionalEvidenceV434' in row for row in axes) != 1 or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V434', baseVersion=433,
                     parentSha256=sha(sources[0][1]), incrementV434=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V434', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV434=evidence))
    output.mkdir()
    (output / 'conoscenza-v434.json').write_bytes(kb)
    (output / 'rendiconto-v434.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
