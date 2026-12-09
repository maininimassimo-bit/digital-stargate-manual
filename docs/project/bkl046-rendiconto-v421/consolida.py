"""Reconcile the verified Trifid ZTF held-out sensitivity results without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = 'edaefe613f8a8b051e079388afe8c152067f2429'
STUDY = '2a5926765fa542cb64512700033b685c9b410c84'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v420-Terza-Coppia-ZTF-20261209.zip',
                  'ddae44b1fb35012cbdbeb1dbc890cb47e029defdd568fb04aea1da547dfac002')
STUDY_ARCHIVE = ('BKL046-ZTF-Trifida-Confronto-Tre-Coppie-Riscontro-20261209.zip',
                 '839e9b4adcb4b2f66599d09c047f482bd5acc7bff36fe959791c4f1cba679303')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v420/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v420.json', 'rendiconto-v420.json')]
    jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-confronto-tre-coppie-20261209/riscontro/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-confronto-tre-coppie-20261209/riscontro/pixel.json',
                 STUDY_ARCHIVE, 'pixel.json'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study, pixel = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    common = [row for row in study['common'] if len(row['pairs']) == 3]
    if (study['nativeExecutions'] or study['scientificClosure'] or study['newExposures']
            or study['visitNights'] != 6 or not study['originalMetricsReproduced']
            or [row['holdout'] for row in common] != [3, 6]
            or len(common[1]['p90ByPair']) != 3 or common[0]['p90ByPair']
            or pixel['equalBitPatterns'] != 1093675 or pixel['originalUrlProven'] or pixel['localFitsReplaced']):
        raise ValueError('Unexpected common-roster or overlap results')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'ztfThreePairCommonRoster': study, 'pixelCorroboration': pixel, 'pixelSource': sources[3][2],
                'independentNewExposures': 0, 'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'PSF_PIXEL/3', 'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV421=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV421' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V421', baseVersion=420,
                     parentSha256=sha(sources[0][1]), incrementV421=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V421', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV421=evidence))
    output.mkdir()
    (output / 'conoscenza-v421.json').write_bytes(kb)
    (output / 'rendiconto-v421.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
