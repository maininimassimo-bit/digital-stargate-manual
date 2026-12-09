"""Reconcile the verified Trifid ZTF six-night color comparison results without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '48022fbbb4ffa740bc2b0fc983fdae0e1eab1e5c'
STUDY = 'e993aab12fc94178938a40270beffde9a0052e53'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v422-Fase-CFA-40D-20261209.zip',
                  '09f43d9eae39be01bd613216e75102a0798b81019c3fc63bbf1ccb3c7a617f88')
STUDY_ARCHIVE = ('BKL046-ZTF-Trifida-Colore-Tre-Coppie-Riscontro-20261209.zip',
                 'ce95d534c37736456012952c0372373ea913be4f4c84abf7b7e92c62ad12fb65')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v422/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v422.json', 'rendiconto-v422.json')]
    jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-colore-tre-coppie-20261209/riscontro/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    groups = study['groups']
    if (study['nativeExecutions'] or study['scientificClosure'] or study['absoluteFluxValidation']
            or not study['baselineReproduced'] or study['nights'] != 6
            or [row['commonColourMatches'] for row in groups] != [2, 6]
            or study['uniqueColourMatches'] != 14):
        raise ValueError('Unexpected six-night Trifid colour comparison')
    for pair in groups[1]['commonPairs']:
        recipes = pair['zeroPointAndColour']['recipes']
        moment, raw = recipes['trainingMoments'], recipes['unconvolved']
        if not (moment['3']['p90AbsMag'] < raw['3']['p90AbsMag']
                and moment['7']['p90AbsMag'] > raw['7']['p90AbsMag']):
            raise ValueError('Unexpected signs on common colour matches')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'ztfThreePairFitsColourComparison': study,
                'independentNewExposures': 0, 'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'PSF_PIXEL/3', 'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV423=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV423' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V423', baseVersion=422,
                     parentSha256=sha(sources[0][1]), incrementV423=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V423', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV423=evidence))
    output.mkdir()
    (output / 'conoscenza-v423.json').write_bytes(kb)
    (output / 'rendiconto-v423.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
