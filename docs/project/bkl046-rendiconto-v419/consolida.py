"""Reconcile the verified Trifid ZTF held-out sensitivity results without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '24ecd92aba0bc108d9e75f492c0e091528253004'
STUDY = '3cb0064cb0ed0dbe357fb06e11408ce4171460c9'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v418-Sensibilita-Stelle-ZTF-20261209.zip',
                  'c8a06f5caef6af621fa236acac5e434f36bce90b4f88d26d0fb17c4bbe535a2e')
STUDY_ARCHIVE = ('BKL046-ZTF-Trifida-Centro-Influenza-Riscontro-20261209.zip',
                 '8b43a7a947b9b7602361e5f98430ed01bbc257396060789112ffe0a95128170e')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v418/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v418.json', 'rendiconto-v418.json')]
    jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-centro-influenza-20261209/riscontro/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    common = study['commonStars']
    correction = study['v418FieldCorrection']
    admitted = [fold for pair in study['allStars'] for fold in pair if fold['subsetsMeetMinimum']]
    if (study['nativeExecutions'] or study['scientificClosure'] or study['newExposures']
            or not study['originalMetricsReproduced'] or [row['commonHoldout'] for row in common] != [4, 7]
            or len(common[1]['pairs']) != 2 or sum(row['omissions'] for row in admitted) != 26
            or not correction['catalogueCentreOutsideImages'] or correction['year'] != 2018
            or not 1.875 < correction['offsetDegrees'] < 1.876):
        raise ValueError('Unexpected centre-corrected ZTF held-out sensitivity results')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'ztfHoldoutSensitivity': study, 'correctsVersion': 418, 'correctedV418Field': 'ZTF_2018_OFFSET_CONTROL',
                'independentNewExposures': False, 'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'PSF_PIXEL/3', 'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV419=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV419' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V419', baseVersion=418,
                     parentSha256=sha(sources[0][1]), incrementV419=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V419', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV419=evidence))
    output.mkdir()
    (output / 'conoscenza-v419.json').write_bytes(kb)
    (output / 'rendiconto-v419.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
