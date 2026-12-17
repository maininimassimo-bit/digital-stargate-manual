"""Reconcile the verified M20 Trifid aperture correction transfer across exposures without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '19b1c2abb6554092b000ac2cb27202d76f0c5ec9'
STUDY = '54e2b38eaed9432f689bf390fbbf2d0aab96f8a3'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v410-Correzione-Apertura-Trifida-20261209.zip',
                  'a2bb62e3ccbf0d3245fc736d038cda8be38b6fa549facc5b482f7cda61cea7ad')
STUDY_ARCHIVE = ('BKL046-ZTF-Trifida-Trasferimento-Correzione-20261209.zip',
                 '62a8db6bc1d523e0c8e8e7bf5679762d566273e1c68d80b27f140e9e9e6f3e90')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v410/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v410.json', 'rendiconto-v410.json')]
    jobs.append((STUDY, 'docs/project/bkl046-ztf-trifida-trasferimento-correzione-20261209/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    data = study['summary']
    if (study['nativeExecutions'] or study['scientificClosure'] or study['targetUsedInTransferredOffset']
            or not study['fullLocalReplayVerified'] or not study['disjointTrainingAndHoldoutStars']
            or not study['kernelRemainsTrainedOnContemporaryPair']
            or [(row['trials'], row['improvedVsNoApertureCorrection'], row['improvedVsLocal']) for row in data] !=
               [(6,6,0),(12,12,3),(6,5,4),(12,12,7)]):
        raise ValueError('Unexpected independent aperture-transfer scope')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'transferSummary': data,
                'sameExposureAndStarSamplesReusedAcrossDirections': True,
                'targetUsedInTransferredOffset': False, 'kernelRemainsTrainedOnContemporaryPair': True,
                'absoluteFluxValidationStillOpen': True, 'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'PSF_PIXEL/3', 'NOISE_FLUX/3'}
    axes = [dict(row, additionalEvidenceV411=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV411' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V411', baseVersion=410,
                     parentSha256=sha(sources[0][1]), incrementV411=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V411', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV411=evidence))
    output.mkdir()
    (output / 'conoscenza-v411.json').write_bytes(kb)
    (output / 'rendiconto-v411.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
