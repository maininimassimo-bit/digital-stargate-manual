"""Reconcile the verified M20 frozen local AI rule-conformance results without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '089336ed00ec97e6fbccf153e5577b340a1f73d5'
STUDY = '6f259e127d5715f618b046d084688a50e8e17696'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v414-Coppia-Osservata-Trifida-20261209.zip',
                  '1e011bbbaf1435e539ab3f22b611bd25919ff475dae5cfe75ce68657fc0cbcb7')
STUDY_ARCHIVE = ('BKL046-IA-Regole-Ripetibilita-Riscontro-20261209.zip',
                 'a7d424f74ee77a4e73a9d79edfb2695d276757d8d587d64984419be37a82e80e')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v414/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v414.json', 'rendiconto-v414.json')]
    jobs.append((STUDY, 'docs/project/bkl046-ia-regole-ripetibilita-20261209/riscontro/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    if (study['nativeExecutions'] or study['scientificClosures'] or study['externalInferenceCalls']
            or study['physicalConfirmatoryUnits'] or not study['localServerExited']
            or study['syntheticUnits'] != 18 or study['requests'] != 108
            or sum(study['formats'].values()) != 108 or len(study['units']) != 18):
        raise ValueError('Unexpected independent synthetic-unit evaluation')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'repeatability': study,
                'evidenceUnitIsSynthetic': True, 'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'VERSION_BACKEND/3'}
    axes = [dict(row, additionalEvidenceV415=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV415' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V415', baseVersion=414,
                     parentSha256=sha(sources[0][1]), incrementV415=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V415', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV415=evidence))
    output.mkdir()
    (output / 'conoscenza-v415.json').write_bytes(kb)
    (output / 'rendiconto-v415.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
