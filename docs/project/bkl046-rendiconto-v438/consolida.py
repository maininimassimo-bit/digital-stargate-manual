"""Reconcile the corrected N11B background fit and spatial transfer limit."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '83be919c74b6257bc135da0c4674b531ea6f214f'
STUDY = '3338d22969f7e8cc9408c4d03e8a3340bff40386'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v437-CFA-Copertura-Fasi-20261209.zip',
                  'ffa93f501511b005ffcaa2b3d580bc06a6c9da1507d5855abeb8f8ef6b7ad35d')
STUDY_ARCHIVE = ('BKL046-N11B-Fondo-Gain-PAM-20261209.zip',
                 '6151d0e567dc507e66a91d26cbc22072124abbdb89a9774c4758a6d47959c9a0')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v437/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v437.json', 'rendiconto-v437.json')]
    jobs.append((STUDY, 'docs/project/bkl046-n11b-fondo-gain-pam-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    if (study['protocol'] != 'BKL046_N11B_AREA_CORRECTED_BACKGROUND_QUADRANTS_V1'
            or study['gridApertures'] != 87 or not study['sameArchivedVisits'] or not study['originalFitsReproduced']
            or not study['oneStellarGainReferencePerBand'] or study['physicalBackgroundOriginDetermined']
            or study['absoluteFluxQualified'] or study['nativeExecutions'] or study['scientificClosure']):
        raise ValueError('Unexpected diffuse verification scope')
    narrow = study['bands']['f660n']['results']['correctedNominalArea']
    if (not .091 < narrow['stellarGainPlane']['meanHeldOutRms'] < .093
            or abs(narrow['scale']['centerResidual']) >= abs(narrow['stellarGainPlane']['centerResidual'])
            or any(p['rms'] >= q['rms'] or p['quadrant'] != q['quadrant']
                   for p,q in zip(narrow['stellarGainPlane']['quadrants'],narrow['additive']['quadrants'],strict=True))):
        raise ValueError('Reported in-grid and external-center tradeoff differs')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]],
                'n11bNominalAreaBackgroundFit': study, 'newIndependentVisits': 0,
                'nativeExecutions': 0, 'scientificClosure': False}
    axes = [dict(row, additionalEvidenceV438=evidence) if row['id'] == 'DIFFUSE_BACKGROUND/2' else row for row in ledger['axes']]
    if sum('additionalEvidenceV438' in row for row in axes) != 1 or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V438', baseVersion=437,
                     parentSha256=sha(sources[0][1]), incrementV438=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V438', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV438=evidence))
    output.mkdir()
    (output / 'conoscenza-v438.json').write_bytes(kb)
    (output / 'rendiconto-v438.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
