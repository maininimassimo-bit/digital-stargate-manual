"""Reconcile the verified M20 independent Trifid night availability without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '8750858f1101e3b1cc2180099d2a63b8a0fe5ca9'
STUDY = '7525694b22019a1486f4828ee7a512b8465f04b3'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v406-Trifida-Fotometria-20261209.zip',
                  '339945261b4af5619145bf4d127dba23b395d5a7e16de2ccd2636e97ba24cf63')
STUDY_ARCHIVE = ('BKL046-ZTF-Trifida-Notti-Replica-20261209.zip',
                 'a8a810da01e322e0614672c45b53492f9b1c39bc793ede2e56fdb98d67f2d499')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v406/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v406.json', 'rendiconto-v406.json')]
    jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-notti-replica-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    for name in ('acquisizione.json','piano-archivio.json'):
        jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-notti-replica-20261209/'+name, STUDY_ARCHIVE, name))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study, acquisition, geometry = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    pairs = study['pairs']
    products = [item for attempt in acquisition['attempted'] for item in attempt['products']]
    available = [item for item in products if item.get('sha256')]
    if (study['scientificClosure'] or study['nativeExecutions'] or study['retainedGaiaStars'] != 12
            or acquisition['selected'] is not None or len(products) != 12 or len(available) != 3
            or any(item['role'] != 'mskimg' for item in available)
            or [item['stamp'] for item in geometry['selected']] != pairs[1]['referenceIds']
            or [row['pairedStars'] for row in pairs] != [6,5]
            or any(row['state'] != 'INSUFFICIENT_MOMENT_TRAINING' for row in pairs)):
        raise ValueError('Unexpected independent-night support')
    evidence = {'source': [row[2] for row in sources[2:]], 'predecessors': [row[2] for row in sources[:2]],
                'replicaPairs': pairs, 'plannedScienceProductsNotAcquired': 6,
                'transferAcrossNightPairsVerified': False, 'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'PSF_PIXEL/3', 'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV407=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV407' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V407', baseVersion=406,
                     parentSha256=sha(sources[0][1]), incrementV407=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V407', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV407=evidence))
    output.mkdir()
    (output / 'conoscenza-v407.json').write_bytes(kb)
    (output / 'rendiconto-v407.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
