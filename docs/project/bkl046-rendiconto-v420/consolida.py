"""Reconcile the verified Trifid ZTF held-out sensitivity results without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '934f01184378f2adf611a9855966e52700a1305d'
STUDY = '7518afd5c801bfa8245a642f64b0aade80d12b67'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v419-Trifida-Centro-20261209.zip',
                  '72d524c16151d025487f75cfe9f51b1adcf615e29f75714771b122effeb6354d')
STUDY_ARCHIVE = ('BKL046-ZTF-Trifida-Terza-Coppia-Riscontro-20261209.zip',
                 '9ec153551d9703dfa1f3c973bed4acfab131efc48dc58a693c59846b2cc1bc56')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v419/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v419.json', 'rendiconto-v419.json')]
    jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-terza-coppia-20261209/riscontro/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    metrics = study['result']['newMetrics']
    if (study['nativeExecutions'] or study['scientificClosure'] or study['independentNewExposures'] != 2
            or study['receipt']['pair'] != ['20250510418773', '20250607376458']
            or len(study['receipt']['accepted']) != 4 or [row['heldout'] for row in metrics] != [6, 11]
            or any(row['p90']['trainingMoments']['shape'] >= row['p90']['unconvolved']['shape']
                   or row['p90']['trainingMoments']['3'] <= row['p90']['unconvolved']['3'] for row in metrics)):
        raise ValueError('Unexpected independent third-pair results')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'ztfIndependentThirdPair': study,
                'independentNewExposures': 2, 'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'PSF_PIXEL/3', 'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV420=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV420' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V420', baseVersion=419,
                     parentSha256=sha(sources[0][1]), incrementV420=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V420', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV420=evidence))
    output.mkdir()
    (output / 'conoscenza-v420.json').write_bytes(kb)
    (output / 'rendiconto-v420.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
