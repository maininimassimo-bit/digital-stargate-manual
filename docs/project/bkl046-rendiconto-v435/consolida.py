"""Reconcile the channel-dependent high-code inventory."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '0dbd15f9899e956c6ba51831f2e4695d19d13ec7'
STUDY = 'ee6994cc8b3c92bc86cdc272852c275875b316fc'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v434-Controllo-Dark-20261209.zip',
                  'a5d2c6a65d639d999547619dece306b57924147039ff17d5837672a77e63713c')
STUDY_ARCHIVE = ('BKL046-EOS6D-Codici-Estremi-M51-Leo-20261209.zip',
                 'b3a1a29ac25d76c828514b40e739a3bfbbc08396d1d2f7d3f135a9726e9068ba')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v434/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v434.json', 'rendiconto-v434.json')]
    jobs.append((STUDY, 'docs/project/bkl046-eos6d-codici-estremi-m51-leo-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    if (study['protocol'] != 'BKL046_EOS6D_EXTREME_RAW_CFA_TWO_FIELDS_V1' or study['lightFrames'] != 15
            or study['darkFrames'] != 3 or study['whiteDecoderDN'] != 12507 or study['plateauDN'] != [14042,14043]
            or study['temperatureVerified'] or study['physicalSaturationInferred']
            or study['nativeExecutions'] or study['scientificClosure']):
        raise ValueError('Unexpected CFA high-code scope')
    expected = {'R': (5,1361,1186),'G1': (9,2441,2199),'G2': (4,2419,2189),'B': (7,1845,1620)}
    cohorts = {key: value for key,value in
        knowledge['incrementV434']['fixedDetectorDarkControl']['inputSha256'].items() if key != 'dark'}
    if set(study['phases']) != set(expected):
        raise ValueError('Unexpected CFA phases')
    for label, (recurrent, outside, plateau) in expected.items():
        row = study['phases'][label]
        groups = row['groups']
        if (row['allLightSites'] != recurrent or row['allLightAndAllDarkSites'] != recurrent
                or row['allLightOutsideAnyDark'] != 0
                or {key:[item['rawSha256'] for item in rows] for key,rows in groups.items()} != cohorts):
            raise ValueError(f'Unexpected recurrence for {label}')
        observations = [item for group in groups.values() for item in group]
        if (sum(item['notSeenInAnyDark'] for item in observations),
                sum(item['notSeenInAnyDarkAtPlateau'] for item in observations)) != (outside,plateau):
            raise ValueError(f'Unexpected high-code totals for {label}')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]],
                'channelHighCodePersistence': study, 'physicalSaturationInferred': False,
                'nativeExecutions': 0, 'scientificClosure': False}
    axes = [dict(row, additionalEvidenceV435=evidence) if row['id'] == 'SATURATION_BLEND/3' else row for row in ledger['axes']]
    if sum('additionalEvidenceV435' in row for row in axes) != 1 or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V435', baseVersion=434,
                     parentSha256=sha(sources[0][1]), incrementV435=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V435', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV435=evidence))
    output.mkdir()
    (output / 'conoscenza-v435.json').write_bytes(kb)
    (output / 'rendiconto-v435.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
