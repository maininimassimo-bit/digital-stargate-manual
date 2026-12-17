"""Attach the verified sensor-versus-sky control without inferring a cause."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '23c3953c0ca76e3413c41048eb3b8ba31eaf16b5'
STUDY = '64fa47901a99a94d5dae9a5f36514cf7da08006d'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v430-Covarianza-M51-Adiacente-20261209.zip',
                  '6b382cd254a7429cd50be212d8bbe038f68216b6de7e3f972b760a8b89e358df')
STUDY_ARCHIVE = ('BKL046-M51-Cielo-Sensore-Covarianza-20261209.zip',
                 'a17ba459fadbbb90c472e061713d2b8c15d73054d0aef127610a47fc2ebc273b')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v430/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v430.json', 'rendiconto-v430.json')]
    jobs.append((STUDY, 'docs/project/bkl046-m51-cielo-sensore-covarianza-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    if (study['nativeExecutions'] or study['scientificClosure'] or study['scalarInstrumentAttribution']
            or not study['integerCfaSampling'] or study['nightCount'] != 1 or study['rawFrameCount'] != 6
            or study['controlDisplacementNativePx'] != 32):
        raise ValueError('Unexpected sky-versus-sensor scope')
    cases = [(group,pair['gapSeconds'],channel,result)
             for group, pairs in study['cohorts'].items() for pair in pairs
             for channel,result in pair['channels'].items()]
    if len(cases) != 8 or sum(result['skyMinusSensor'] > 0 for _,_,_,result in cases) != 6:
        raise ValueError('Sky and detector contrast differs')
    controls = set()
    for group,gap,channel,result in cases:
        blocks = result['spatialBlockBootstrap']
        if (set(blocks) != {'2','3'} or result['pairedBootstrapColumns'] != ['skyMinusSensor','skyMinusControlAverage']
                or any(not row['quantile025_50_975'][0][0] < 0 < row['quantile025_50_975'][0][2]
                       for row in blocks.values())):
            raise ValueError('Paired detector contrast interval differs')
        if all(row['quantile025_50_975'][1][0] > 0 for row in blocks.values()):
            controls.add((group,gap,channel))
    if controls != {('adjacent',100,'blue'),('sparse',4021,'red')}:
        raise ValueError('Offset-control contrasts differ')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]],
                'm51SkyDetectorCorrelationControl': study, 'independentNewExposures': 0,
                'nativeExecutions': 0, 'scientificClosure': False}
    axes = [dict(row, additionalEvidenceV431=evidence) if row['id'] == 'NOISE_FLUX/3' else row for row in ledger['axes']]
    if sum('additionalEvidenceV431' in row for row in axes) != 1 or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V431', baseVersion=430,
                     parentSha256=sha(sources[0][1]), incrementV431=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V431', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV431=evidence))
    output.mkdir()
    (output / 'conoscenza-v431.json').write_bytes(kb)
    (output / 'rendiconto-v431.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
