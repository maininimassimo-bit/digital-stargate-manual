"""Reconcile the verified M20 wide-footprint per-exposure kernel comparison without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '5a1565551e361e105f9b12748a71666737078023'
STUDY = '4bf64bfbdbdc745b4a182fe84fdfbca3e30b03e8'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v404-Guardia-M20-20261209.zip',
                  '879b5dbd7e1c7a5bbdf4e3f1ad5360493639b4e3a588fd046dd64380684e9491')
STUDY_ARCHIVE = ('BKL046-MARS-ZTF-M20-Copertura-Filtro-1800-20261209.zip',
                 '5536e85163be5bc8962f4d69df2d3c2ad4a06e4ddb3ed174e281424023de7787')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v404/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v404.json', 'rendiconto-v404.json')]
    jobs.append((STUDY, 'docs/project/bkl046-mars-ztf-m20-copertura-filtro-1800-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    pairs = study['pairs']
    intersection = study['commonHoldoutAcrossPairs']
    if (study['scientificClosure'] or study['nativeExecutions'] or study['independentNewExposures']
            or not study['sameFITSAndKernel'] or [row['supportRadiusByImage'] for row in pairs] != [[2,0],[0,2]]
            or [[fold['evaluated'] for fold in row['directional']] for row in pairs] != [[False,False],[True,True]]
            or [row['matchedHeldoutStars'] for row in intersection] != [4,8]
            or any(row['bothPairsMeetHeldoutAndTrainingMinimums'] for row in intersection)):
        raise ValueError('Unexpected trial scope or values')
    for metrics in pairs[1]['statistics']:
        empirical, control = metrics['trainingMoments'], metrics['unconvolved']
        if not (empirical['flux']['3']['p90Abs'] > control['flux']['3']['p90Abs']
                and empirical['flux']['7']['p90Abs'] < control['flux']['7']['p90Abs']
                and empirical['testMomentDifferenceArcsec2']['p90Abs'] < control['testMomentDifferenceArcsec2']['p90Abs']):
            raise ValueError('July metric directions differ')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'pairs': pairs,
                'commonHoldoutAcrossPairs': intersection, 'nativeExecutions': 0, 'scientificClosure': False,
                'transferAcrossNightPairsVerified': False, 'absoluteFluxValidationStillOpen': True}
    targets = {'PSF_PIXEL/3', 'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV405=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV405' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V405', baseVersion=404,
                     parentSha256=sha(sources[0][1]), incrementV405=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V405', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV405=evidence))
    output.mkdir()
    (output / 'conoscenza-v405.json').write_bytes(kb)
    (output / 'rendiconto-v405.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
