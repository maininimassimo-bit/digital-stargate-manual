"""Reconcile the verified Canon 6D photodiode dark sensitivity results without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = 'f609470a665106e2ea8dddb05bc69c7370020e80'
STUDY = 'd04405662450e266c8157cd3b380e2a32d99dda0'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v424-Risposta-Canon6D-20261209.zip',
                  '2e1bf1deaa3ead91fd845cf708dced59573a3f3ade1edc8550faf8c33ebc1093')
STUDY_ARCHIVE = ('BKL046-EOS6D-Curva-Indipendente-Riscontro-20261209.zip',
                 'b31dec3825052d938637454ad67827fbbd52e2f11321fbb867cb0d95edc48c44')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v424/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v424.json', 'rendiconto-v424.json')]
    jobs.append((STUDY, 'docs/project/bkl046-eos6d-curva-indipendente-20261209/riscontro/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    options = study['scenarios']
    if (study['nativeExecutions'] or study['scientificClosure'] or study['independentResponseMeasurement']
            or not study['nominalReproduced'] or not study['lastWavelengthUsesSameTerminalDark']
            or study['heldOutStars'] != 29 or study['fitStars'] != 29
            or set(options) != {'preceding', 'following'}
            or any(not 1e-6 < row['holdoutColourP90Mag'] < 2e-6 for row in options.values())):
        raise ValueError('Unexpected photodiode dark sensitivity')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'canon6dPhotodiodeDarkSensitivity': study,
                'independentNewExposures': 0, 'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'FILTER_COLOR/2'}
    axes = [dict(row, additionalEvidenceV425=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV425' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V425', baseVersion=424,
                     parentSha256=sha(sources[0][1]), incrementV425=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V425', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV425=evidence))
    output.mkdir()
    (output / 'conoscenza-v425.json').write_bytes(kb)
    (output / 'rendiconto-v425.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
