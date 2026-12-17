"""Reconcile the verified M20 frozen local AI rule-conformance results without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '68facf89dda6311051fb3e87a3b7fdf3513fe936'
STUDY = '3c7d30589e366f4129bd57a3bfb1ddd944a25ff4'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v415-Ripetibilita-IA-20261209.zip',
                  '97e89eddf48e7d373af84cfa7acf46b8fe7fdbaea43d17ddf47dd7070bab4b44')
STUDY_ARCHIVE = ('BKL046-IA-Regole-Confronti-Espliciti-Riscontro-20261209.zip',
                 'd5eedc1ea44090fe9ebee82c251078c00b9ada75456fbfcecc64b3136cfcea1d')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v415/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v415.json', 'rendiconto-v415.json')]
    jobs.append((STUDY, 'docs/project/bkl046-ia-regole-confronti-espliciti-20261209/riscontro/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    if (study['nativeExecutions'] or study['scientificClosures'] or study['externalInferenceCalls']
            or study['physicalConfirmatoryUnits'] or study['newIndependentUnits']
            or study['syntheticUnits'] != 18 or study['comparisons'] != 108
            or study['before']['correct'] != 52 or study['after']['correct'] != 73
            or study['corrected'] != 23 or study['regressed'] != 2
            or study['after']['pairedLayoutsDifferent'] != 15
            or study['after']['unitsWithSeedDisagreement'] != 10):
        raise ValueError('Unexpected paired annotation evaluation')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'repeatability': study,
                'evidenceUnitIsSynthetic': True, 'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'VERSION_BACKEND/3'}
    axes = [dict(row, additionalEvidenceV416=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV416' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V416', baseVersion=415,
                     parentSha256=sha(sources[0][1]), incrementV416=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V416', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV416=evidence))
    output.mkdir()
    (output / 'conoscenza-v416.json').write_bytes(kb)
    (output / 'rendiconto-v416.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
