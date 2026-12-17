"""Reconcile the verified M20 per-exposure kernel support diagnostic without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = 'a6ef5d387e4cea608378945cbe9e397c49cb0581'
STUDY = 'ac5c2a99eeb55b0696a823c60d366e88eeb2034d'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v403-Fotometria-M20-20261209.zip',
                  '3920b6f950a839bc877d65363356d62ccde01cde031c0ce66f3e2121da0a9279')
STUDY_ARCHIVE = ('BKL046-MARS-ZTF-M20-Guardia-Direzionale-20261209.zip',
                 'b3c21d03a4d327e25b7e1f74f4952fd2982adbaab086935552ce5dc72c173ff7')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v403/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v403.json', 'rendiconto-v403.json')]
    jobs.append((STUDY, 'docs/project/bkl046-mars-ztf-m20-guardia-direzionale-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    pairs = study['pairs']
    if (study['scientificClosure'] or study['nativeExecutions'] or study['frozenMinimumTrainAndTest'] != 5
            or not study['sameVarianceAndTraining'] or not study['singleMaskPixelSupportVerified']
            or [pair['kernelSupportByExposure'] for pair in pairs] != [[1,0],[0,2]]
            or [pair['directionAwareMaskHoldout'] for pair in pairs] != [[3,8],[0,4]]
            or any(pair['evaluatedFolds'] for pair in pairs)):
        raise ValueError('Unexpected trial scope or values')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'pairs': pairs,
                'transferAcrossFieldsVerified': False, 'absoluteFluxValidationStillOpen': True,
                'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'PSF_PIXEL/3', 'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV404=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV404' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V404', baseVersion=403,
                     parentSha256=sha(sources[0][1]), incrementV404=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V404', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV404=evidence))
    output.mkdir()
    (output / 'conoscenza-v404.json').write_bytes(kb)
    (output / 'rendiconto-v404.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
