"""Reconcile the verified Leo cross-exposure covariance results without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = 'b9c23b3ccf00cca97cc7a008004c3742d30a27b1'
STUDY = '57cb463b5cf32ee3f60b706b5b73ca07bc70a745'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v426-Correlazione-Pose-M51-20261209.zip',
                  'd13f2ad6b0babdf77e31140c78527bfe9c5573056b161da680c8deb9fec7ed90')
STUDY_ARCHIVE = ('BKL046-Leo-Replica-Covarianza-Pose-Riscontro-20261209.zip',
                 '98567c8763e8c152cfe83af6b2d6ffdcd77b4dfa6f172bf4ca588a149c1c5e9e')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v426/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v426.json', 'rendiconto-v426.json')]
    jobs.append((STUDY, 'docs/project/bkl046-leo-replica-covarianza-pose-20261209/riscontro/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    channels = study['channels']
    if (study['nativeExecutions'] or study['scientificClosure'] or not study['differentFieldFromM51']
            or not study['sameNightAsM51'] or not study['astrometryReproduced'] or study['rawExposures'] != 3
            or channels['red']['probes'] != 284 or channels['blue']['probes'] != 283
            or any(len(row['quadrants']) != 4 for row in channels.values())
            or any(not v['quantile025_50_975'][0] < 0 < v['quantile025_50_975'][-1]
                   for item in channels.values() for row in item['quadrants']
                   for model in row['bootstrap'].values() for v in model.values())):
        raise ValueError('Unexpected independent-field covariance transfer results')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'leoCrossExposureBlankApertureCovariance': study,
                'independentNewExposures': 0, 'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV427=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV427' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V427', baseVersion=426,
                     parentSha256=sha(sources[0][1]), incrementV427=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V427', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV427=evidence))
    output.mkdir()
    (output / 'conoscenza-v427.json').write_bytes(kb)
    (output / 'rendiconto-v427.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
