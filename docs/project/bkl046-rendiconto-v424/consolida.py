"""Reconcile the verified Canon 6D spectral response sensitivity results without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '5fa3bea94b27f5288147c2ee3a9aa65d85da0b06'
STUDY = '4646fa92735692405e6589dbff7b852b4230bbec'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v423-Colore-Tre-Coppie-20261209.zip',
                  '263ac89f22118ad6e2e3e792780aaa59fd32091649b05c71f4ed5da7df6b9db0')
STUDY_ARCHIVE = ('BKL046-M51-EOS6D-Integrazione-Risposta-Riscontro-20261209.zip',
                 '3d6c382a59693b437ad25875bb8416ce2feaefc98e01f2fb137d5aca408c8ebb')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v423/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v423.json', 'rendiconto-v423.json')]
    jobs.append((STUDY, 'docs/project/bkl046-m51-eos6d-integrazione-risposta-20261209/riscontro/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    fits = study['fits']
    if (study['nativeExecutions'] or study['scientificClosure'] or study['hardwareUncertaintyCalibrated']
            or not study['baselineReproduced'] or not study['quadraturesAgreed']
            or study['heldOutStars'] != 29 or study['poses'] != 3
            or set(fits) != {'nominal720', 'nominal710', '-10', '-5', '5', '10'}):
        raise ValueError('Unexpected Canon 6D response integration comparison')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'canon6dMeasuredCurveSensitivity': study,
                'independentNewExposures': 0, 'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'FILTER_COLOR/2'}
    axes = [dict(row, additionalEvidenceV424=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV424' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V424', baseVersion=423,
                     parentSha256=sha(sources[0][1]), incrementV424=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V424', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV424=evidence))
    output.mkdir()
    (output / 'conoscenza-v424.json').write_bytes(kb)
    (output / 'rendiconto-v424.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
