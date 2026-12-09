"""Reconcile the verified M51 cross-exposure covariance results without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '929072d3e4269656969360d06688fb1a0d51d511'
STUDY = '658d10addd6edf57d3c0fbce95e7fc4b59ac5e8b'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v425-Buio-Fotodiodo-20261209.zip',
                  '323c5fe28b35b67c815e28b5ed091a0b28e1050d09cdb645cb225df161438036')
STUDY_ARCHIVE = ('BKL046-M51-Rumore-Dipendenza-Pose-Riscontro-20261209.zip',
                 'c8835d68cd693a4858f9a599c23395f69f6ab755572cfe8a37732df22153a074')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v425/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v425.json', 'rendiconto-v425.json')]
    jobs.append((STUDY, 'docs/project/bkl046-m51-rumore-dipendenza-pose-20261209/riscontro/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    channels = study['channels']
    if (study['nativeExecutions'] or study['scientificClosure'] or study['independentNightReplication']
            or not study['previousQuadrantsReproduced'] or study['exposures'] != 3
            or study['observingSeries'] != 1 or set(channels) != {'red', 'blue'}
            or any(len(rows) != 4 for rows in channels.values())
            or any(not v['quantile025_50_975'][0] < 0 < v['quantile025_50_975'][-1]
                   for rows in channels.values() for row in rows
                   for v in row['pairedSpatialBlockBootstrap'].values())):
        raise ValueError('Unexpected cross-exposure covariance results')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'm51CrossExposureBlankApertureCovariance': study,
                'independentNewExposures': 0, 'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV426=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV426' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V426', baseVersion=425,
                     parentSha256=sha(sources[0][1]), incrementV426=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V426', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV426=evidence))
    output.mkdir()
    (output / 'conoscenza-v426.json').write_bytes(kb)
    (output / 'rendiconto-v426.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
