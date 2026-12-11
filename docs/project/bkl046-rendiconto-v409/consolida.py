"""Reconcile the verified M20 the Trifid external zero-point and colour comparison without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '9edffbea5c3d2060d0d66f6b0eeb1d47d9333ee6'
STUDY = '2e3a9b03042e6f40562fbd2d1b91cdce37e0280b'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v408-Replica-Fotometria-Trifida-20261209.zip',
                  'ee4e88a8a3a9d5f49608953e87edebb51c37b234ad74aa760498e479da686c1d')
STUDY_ARCHIVE = ('BKL046-ZTF-Trifida-ZeroPoint-20261209.zip',
                 '0aece39fd6df249bf72172b9ce2b6d8796fc41c993c6b4a5517cbb0c64f87dc6')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v408/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v408.json', 'rendiconto-v408.json')]
    jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-zeropoint-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    for name in ('archivio-catalogo.json',):
        jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-zeropoint-20261209/'+name, STUDY_ARCHIVE, name))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study, catalogue_archive = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    common = study['commonFolds']
    if (study['scientificClosure'] or study['nativeExecutions'] or study['absoluteFluxValidation']
            or study['usesTrainingDerivedFluxScale'] or study['ps1Rows'] != 38806
            or catalogue_archive['verifiedCopies'] != 2 or len(study['colourMatches']) != 13
            or [item['count'] for item in common] != [4,7]):
        raise ValueError('Unexpected zero-point diagnostic scope')
    [early,late] = common[1]['pairs']
    for row in (early,late):
        test = row['zeroPointAndColour']
        metrics = test['recipes']
        if (test['count'] != 6 or metrics['trainingMoments']['3']['p90AbsMag'] >= metrics['unconvolved']['3']['p90AbsMag']
                or metrics['trainingMoments']['7']['p90AbsMag'] <= metrics['unconvolved']['7']['p90AbsMag']):
            raise ValueError('PS1-matched photometric directions differ')
    control = late['zeroPointMatched']['recipes']
    if control['trainingMoments']['7']['p90AbsMag'] >= control['unconvolved']['7']['p90AbsMag']:
        raise ValueError('Expected sign sensitivity to the colour term')
    evidence = {'source': [row[2] for row in sources[2:]], 'predecessors': [row[2] for row in sources[:2]],
                'commonFolds': common, 'colourMatchedStars': 13, 'commonColourMatchedStars': 6,
                'r7DirectionSensitiveToColourCalibration': True, 'nativeExecutions': 0, 'scientificClosure': False,
                'absoluteFluxValidationStillOpen': True}
    targets = {'PSF_PIXEL/3', 'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV409=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV409' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V409', baseVersion=408,
                     parentSha256=sha(sources[0][1]), incrementV409=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V409', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV409=evidence))
    output.mkdir()
    (output / 'conoscenza-v409.json').write_bytes(kb)
    (output / 'rendiconto-v409.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
