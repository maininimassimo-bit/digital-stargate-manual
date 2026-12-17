"""Reconcile the independent-exposure replay with the canonical ledger."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = 'd13245e98e88a8584576c7eb9d0ff808db2278e3'
STUDY = 'b8e0fdef3f2efacac2bc7ef1cf96c1fa01ae7482'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v432-Impronta-Sensore-20261209.zip',
                  '01a6204d28a19140d7cc83141832a490135502e6cd04de81997a07ab6488aed2')
STUDY_ARCHIVE = ('BKL046-M51-Leo-Impronta-Replica-20261209.zip',
                 'd7de8d84057eb9d9e79344d8cfe85d7b616557c1c138b831e34a0eda01cbca81')
CAPSULE = 'BKL046-M51-Leo-Impronta-Replica-RAW-20261209.zip'
CAPSULE_SHA = '33024bed0715fa37a3c2c2a949b01d296b92b4961ea688015843789896af8e82'


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v432/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v432.json', 'rendiconto-v432.json')]
    jobs.extend((STUDY, f'docs/project/bkl046-m51-leo-impronta-replica-20261209/{name}', STUDY_ARCHIVE, name)
                for name in ('riscontro.json', 'acquisizione.json', 'archivio-raw.json'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study, acquisition, archive = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    if (study['protocol'] != 'BKL046_DISJOINT_FIELD_FIXED_SENSOR_REPLAY_V1'
            or study['nativeExecutions'] or study['scientificClosure'] or study['instrumentAttribution']
            or study['nightCount'] != 1 or study['distinctFromPriorRawFrames'] != 6
            or study['acquisitionSha256'] != sha(sources[3][1])):
        raise ValueError('Unexpected replay scope')
    existing = set(knowledge['incrementV432']['fixedDetectorCrossFieldCorrelation']['rawSha256'])
    samples = acquisition['samples']
    if set(samples) != {'Leo','M51'} or any(len(group) != 3 for group in samples.values()):
        raise ValueError('Unexpected frame inventory')
    hashes = {row['sha256'] for group in samples.values() for row in group}
    if len(hashes) != 6 or hashes & existing:
        raise ValueError('Replay exposures overlap')
    if (archive['archive'] != CAPSULE or archive['sha256'].lower() != CAPSULE_SHA or archive['copies'] != 2
            or archive['entriesVerified'] != 7 or archive['acquisitionSha256'].lower() != sha(sources[3][1])):
        raise ValueError('Archive receipt differs')
    cases = study['cases']
    if set(cases) != {'red','blue'}:
        raise ValueError('Unexpected channel set')
    for channel, row in cases.items():
        if not 240 <= row['commonPositions'] <= 315 or set(row['blocks']) != {'2','3'}:
            raise ValueError(f'Unexpected common sample for {channel}')
        for result in row['blocks'].values():
            lo, median, hi = result['interval']
            if not (lo < median < hi and lo < 0 < hi):
                raise ValueError(f'Interval does not match the reported result for {channel}')
    evidence = {'sources': [row[2] for row in sources[2:]], 'predecessors': [row[2] for row in sources[:2]],
                'fixedDetectorCrossFieldReplay': study, 'newRawAcquisitions': 6,
                'redReplicationCriterionMet': False, 'nativeExecutions': 0, 'scientificClosure': False}
    axes = [dict(row, additionalEvidenceV433=evidence) if row['id'] == 'NOISE_FLUX/3' else row for row in ledger['axes']]
    if sum('additionalEvidenceV433' in row for row in axes) != 1 or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V433', baseVersion=432,
                     parentSha256=sha(sources[0][1]), incrementV433=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V433', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV433=evidence))
    output.mkdir()
    (output / 'conoscenza-v433.json').write_bytes(kb)
    (output / 'rendiconto-v433.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
