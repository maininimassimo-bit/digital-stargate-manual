"""Reconcile the verified M20 independent Trifid wide-footprint photometry without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '17881f89d082637bfcfb44853c2cdf8f7098026c'
STUDY = 'af811fda6ffdab422653ddfd801bd66472f01548'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v407-Replica-Trifida-20261209.zip',
                  '0a1242e2089de3aeaf8bcf6de11645e24d98940015be938208a8a3645c948f40')
STUDY_ARCHIVE = ('BKL046-ZTF-Trifida-Ritagli-Estesi-20261209.zip',
                 '4c1b6cef7c7080c3cfa201e3729b76a52404069bb10bb77254186bdce95d8bdc')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v407/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v407.json', 'rendiconto-v407.json')]
    jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-ritagli-estesi-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    for name in ('recupero-singolo.json','archivio-fits.json'):
        jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-ritagli-estesi-20261209/'+name, STUDY_ARCHIVE, name))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study, acquisition, fits_archive = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    result = study['result']
    common = study['commonSpatialHoldouts']
    if (study['scientificClosure'] or study['nativeExecutions'] or study['rosterCount'] != 55
            or not study['independentNightPairs'] or not study['detectorDiffersBetweenPairs']
            or not acquisition['complete'] or len(acquisition['accepted']) != 4
            or fits_archive['products'] != 4 or fits_archive['verifiedCopies'] != 2
            or result['state'] != 'COMPLETE' or result['pairedStars'] != 23
            or [row['heldout'] for row in study['newMetrics']] != [5,8]
            or [row['count'] for row in common] != [4,7] or common[0]['p90AcrossPairs']):
        raise ValueError('Unexpected independent-night support')
    for row in common[1]['p90AcrossPairs']:
        if not (row['trainingMoments']['3'] < row['unconvolved']['3']
                and row['trainingMoments']['7'] > row['unconvolved']['7']):
            raise ValueError('Common Trifid aperture directions differ')
    evidence = {'source': [row[2] for row in sources[2:]], 'predecessors': [row[2] for row in sources[:2]],
                'replica': result, 'commonSpatialHoldouts': common, 'sameRadiiTrendOnSevenSharedStars': True,
                'generalizableTransferAcrossNightPairsVerified': False, 'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'PSF_PIXEL/3', 'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV408=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV408' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V408', baseVersion=407,
                     parentSha256=sha(sources[0][1]), incrementV408=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V408', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV408=evidence))
    output.mkdir()
    (output / 'conoscenza-v408.json').write_bytes(kb)
    (output / 'rendiconto-v408.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
