"""Reconcile observed-phase CFA support and the offline common-scale comparator."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '7110e9499cce223df00829d4096fd251b0305dac'
STUDY = '70bafa544155a617b2c61fd84a059871a11fede6'
COMPARATOR = '4706391916576f54bc5fff873db01a77749ebe33'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v436-Dither-Gaia-20261209.zip',
                  '5a2d7a72d8b4ca5fc41b56b821a79e5efc2aea3c40317ae0cf90649538e1123b')
STUDY_ARCHIVE = ('BKL046-Leo-CFA-Copertura-Fasi-20261209.zip',
                 '54da5d6cde18570b811288597711bf0993f1cce876e306fd780facc8a7bce791')
COMPARATOR_ARCHIVE = ('BKL046-Variable15-Escala-Comune-20261209.zip',
                      '028ad7aab752b7f41e83f1221ca1a8a90fa20635eb3e8d64f3c971c3fd236923')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    for preceding, following in [(PARENT,COMPARATOR),(COMPARATOR,STUDY)]:
        relation = gh(f'compare/{preceding}...{following}')
        if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != preceding:
            raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v436/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v436.json', 'rendiconto-v436.json')]
    jobs.append((STUDY, 'docs/project/bkl046-leo-cfa-copertura-fasi-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    jobs.append((COMPARATOR, 'docs/project/bkl046-variable15-scala-comune-20261209/riscontro.json',
                 COMPARATOR_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=4) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study, comparator = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    if (study['protocol'] != 'BKL046_LEO_CFA_OBSERVED_PHASE_COVERAGE_V1'
            or study['heldOutStars'] != 53 or study['outputScale'] != 2
            or not study['threeFramesFromOneNight'] or not study['localTranslationOnly'] or study['detectorMasksApplied']
            or study['nativeExecutions'] or study['scientificClosure']):
        raise ValueError('Unexpected observed support scope')
    expected = {'0.7':(50,326,30), '1.0':(53,592,69)}
    if set(study['results']) != set(expected):
        raise ValueError('Unexpected drop-width sweep')
    for width,(n,covered,overlap) in expected.items():
        row = study['results'][width]
        rgb = row['measuredUnion']['RGB']
        red = row['measuredThreePoses']['R']
        if (rgb['increasedPositions'] != n or rgb['meanRepeated'] != 0
                or rgb['meanCoverage'] != covered / (53*16)
                or red['meanCoverage'] != overlap / (53*16) or red['meanRepeated'] != .25):
            raise ValueError(f'Unexpected measured support for drop width {width}')
    if (comparator['protocol'] != 'BKL046_VARIABLE15_COMMON_OUTPUT_SCALE_V1'
            or not comparator['builtInSyntheticInput'] or comparator['nativeCustodyVerified']
            or comparator['nativeExecutions'] or comparator['scientificClosure']
            or comparator['alignedFullCellsPerCase'] != 9 or comparator['coarseCases'] != 24
            or comparator['commonSamplingScale'] != 1
            or min(comparator['minimumPairwiseProjectiveDiscriminationAfterAggregation'].values()) <= 1e-6):
        raise ValueError('Unexpected offline comparator scope')
    evidence = {'sources': [source[2] for source in sources[2:]], 'predecessors': [row[2] for row in sources[:2]],
                'cfaObservedPhaseCoverage': study, 'offlineCommonScaleComparator': comparator,
                'matchedNativeScaleVerified': False,
                'nativeExecutions': 0, 'scientificClosure': False}
    observed = {'CFA_DITHER_DRIZZLE/2','CFA_DITHER_DRIZZLE/3','CFA_DITHER_DRIZZLE/4'}
    axes = [dict(row, additionalEvidenceV437=evidence) if row['id'] in observed else row for row in ledger['axes']]
    if {row['id'] for row in axes if 'additionalEvidenceV437' in row} != observed or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V437', baseVersion=436,
                     parentSha256=sha(sources[0][1]), incrementV437=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V437', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV437=evidence))
    output.mkdir()
    (output / 'conoscenza-v437.json').write_bytes(kb)
    (output / 'rendiconto-v437.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
