"""Reconcile the verified M20 frozen local AI rule-conformance results without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = 'a3412477fdea4f3658e5697780ac940c43fd2a25'
STUDY = '860b3eaf6092bbcfb2836ebb12a49b0c3efa3906'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v416-Confronti-Espliciti-20261209.zip',
                  '86054d666e703acfec94a1a6844c7d88ccb88cc024412d3c84769ecd4ed97799')
STUDY_ARCHIVE = ('BKL046-IA-Comparatore-Soglie-20261209.zip',
                 'c44bd5a43516918f098e8b5afe3eea94da92d16a283267961ae12ef65f07c97c')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v416/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v416.json', 'rendiconto-v416.json')]
    jobs.append((STUDY, 'docs/project/bkl046-ia-comparatore-soglie-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    if (study['nativeExecutions'] or study['scientificClosures'] or study['physicalConfirmatoryUnits']
            or study['frozenCases'] != 18 or study['frozenPermutationsVerified'] != 108
            or study['stateCombinations'] != 64 or study['truthTablePermutationsVerified'] != 384
            or study['invalidInputsRejected'] != 10):
        raise ValueError('Unexpected deterministic comparator results')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'thresholdReferenceVerification': study,
                'evidenceUnitIsSynthetic': True, 'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'VERSION_BACKEND/3'}
    axes = [dict(row, additionalEvidenceV417=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV417' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V417', baseVersion=416,
                     parentSha256=sha(sources[0][1]), incrementV417=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V417', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV417=evidence))
    output.mkdir()
    (output / 'conoscenza-v417.json').write_bytes(kb)
    (output / 'rendiconto-v417.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
