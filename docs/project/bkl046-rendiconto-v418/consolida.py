"""Reconcile the verified Trifid ZTF held-out sensitivity results without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '6e971186c1b6630309e22e777724e24a7a3a82b9'
STUDY = '79e2a96428991c9973c06282dc89687a44a497db'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v417-Comparatore-Soglie-20261209.zip',
                  '651ab97ab270652f4daad70305739f2327927e1155f5e5075c629733bffe7810')
STUDY_ARCHIVE = ('BKL046-ZTF-Trifida-Influenza-Holdout-Riscontro-20261209.zip',
                 'de54f46ec02b8d897d52f5f25f6cddbf687b6ff860c65ea00e892522dbda412b')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v417/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v417.json', 'rendiconto-v417.json')]
    jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-influenza-holdout-20261209/riscontro/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    june, july = study['pairs']
    small, large = july['folds']
    if (study['nativeExecutions'] or study['scientificClosure'] or study['independentNewExposures']
            or not study['baselineReproduced'] or june['folds']
            or small['omissions'] != 5 or small['subsetsMeetMinimum']
            or large['omissions'] != 16 or not large['subsetsMeetMinimum']
            or large['metrics']['3']['signs'] != {'favorsUnconvolved': 16}
            or large['metrics']['7']['signs'] != {'favorsConvolution': 16}
            or large['metrics']['shape']['signs'] != {'favorsConvolution': 16}):
        raise ValueError('Unexpected ZTF held-out sensitivity results')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'ztfHoldoutSensitivity': study,
                'independentNewExposures': False, 'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'PSF_PIXEL/3', 'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV418=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV418' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V418', baseVersion=417,
                     parentSha256=sha(sources[0][1]), incrementV418=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V418', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV418=evidence))
    output.mkdir()
    (output / 'conoscenza-v418.json').write_bytes(kb)
    (output / 'rendiconto-v418.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
