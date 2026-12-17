"""Reconcile the cross-field concentration result into BKL-046 without a closure."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = 'a3a4fd41a7d8e644524fa30634081598b3cb1577'
STUDY = '58f8a78fa1de86b2ef5fb4bb7328a8ea20ff1830'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v428-Concentrazione-Trifida-20261209.zip',
                  'd5008b31db0dcbbaa70a90c4b21ab6221c8850320a6868c69bffc7f8018e7f43')
STUDY_ARCHIVE = ('BKL046-ZTF-Concentrazione-Trasferimento-Campi-20261209.zip',
                 'ba33ce112635aeec87eac9ff2bf8fa1d29c44b1d0ef494ff48ab75f833872a17')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v428/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v428.json', 'rendiconto-v428.json')]
    jobs.append((STUDY, 'docs/project/bkl046-ztf-concentrazione-trasferimento-campi-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    if (study['nativeExecutions'] or study['newExposures'] or study['scientificClosure'] or study['absoluteFluxValidation']
            or study['sameFilterBandAssumed'] or not study['orionReplayReproduced'] or not study['trifidVerifiedResultReused']
            or study['separateFields'] != 2 or study['distinctNights'] != 10 or study['radiusPixels'] != [3, 7]):
        raise ValueError('Unexpected ZTF scope')
    cross = study['recipeSelectionTransfer']
    if (cross['Orion']['selectedRecipe'] != 'trainingMoments' or cross['Trifid']['selectedRecipe'] != 'header'
            or any(row['heldOutLocalWinner'] == row['selectedRecipe'] for row in cross.values())):
        raise ValueError('Cross-field ranking differs')
    draws = study['orionSixStarSensitivity']
    if len(draws) != 2 or any(row['overlappingDraws'] != 8192 or row['equalSupportStars'] != 6
                              or row['fractionEmpiricalBeatsUnfilteredByPair'][0] != 1
                              or not .4 < row['fractionEmpiricalBeatsUnfilteredByPair'][1] < .6 for row in draws):
        raise ValueError('Six-star sensitivity differs')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]],
                'ztfApertureConcentrationCrossField': study, 'independentNewExposures': 0,
                'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'PSF_PIXEL/3', 'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV429=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV429' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V429', baseVersion=428,
                     parentSha256=sha(sources[0][1]), incrementV429=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V429', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV429=evidence))
    output.mkdir()
    (output / 'conoscenza-v429.json').write_bytes(kb)
    (output / 'rendiconto-v429.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
