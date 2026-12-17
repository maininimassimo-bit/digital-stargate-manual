"""Reconcile the M51 stellar-noise holdout into the BKL-046 knowledge ledger."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = 'f2332abf969d8e256737363cd1a95e23685db527'
STUDY = 'f74615311299106eb1ac37df3fdcbe4a98f464c2'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v396-Fondo-Diffuso-M20-20261209.zip',
                  'eeb7efdac8332b8ea63827502a1124cf5a6f56a957e6bcc45b14afc767258edc')
STUDY_ARCHIVE = ('BKL046-M51-Rumore-Stellare-Pavimento-20261209.zip',
                 '84eae30958d5bae77d763ce4dcc32cf215ac6138f437bea6adfd654b84cace36')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v396/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v396.json', 'rendiconto-v396.json')]
    jobs.append((STUDY, 'docs/project/bkl046-m51-rumore-stellare-pavimento-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    if (study['scientificClosure'] or study['nativeExecutions'] or study['fitStars'] != 29 or
            study['heldOutStars'] != 29 or not all(row['trainAdditiveMagPerExposure'] == 0 for row in study['models'].values())):
        raise ValueError('Unexpected holdout result')
    central = study['models']['central']['heldOut']
    reverse = study['reversedSplitSensitivityOnly']['central']
    if (central['nominal']['outsideJoint95'], central['multiplicative']['outsideJoint95']) != (4, 5):
        raise ValueError('Unexpected joint exceedance')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]],
                'zeroFittedAdditiveFloorAcrossThreeGains': True, 'holdoutCentral': central,
                'reversedSplitCentralSensitivity': reverse, 'nativeExecutions': 0, 'scientificClosure': False}
    axes = [dict(row, additionalEvidenceV397=evidence) if row['id'] == 'NOISE_FLUX/1' else row
            for row in ledger['axes']]
    if sum('additionalEvidenceV397' in row for row in axes) != 1 or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V397', baseVersion=396,
                     parentSha256=sha(sources[0][1]), incrementV397=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V397', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV397=evidence))
    output.mkdir()
    (output / 'conoscenza-v397.json').write_bytes(kb)
    (output / 'rendiconto-v397.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
