"""Reconcile the independent aperture's spectral sensitivity into the knowledge ledger."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import runpy
import sys


PARENT = '65baba8ea99946d646c73abbb231a25492ff67af'
STUDY = 'dd35c02ca653d95afd389b05443a1a691512b815'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209.zip',
                  '0614a1253bc05c30aee05f6c4f063ab5b43298d39562e0d20f723b38b4d50bd4')
STUDY_ARCHIVE = ('BKL046-M20-MUSE-Sensibilita-Spettrale1658-20261209.zip',
                 '37910cbdd110d8c06de3622cec4a15d889685439b95d12d9adaa1418a5bfbaf7')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if hashlib.sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh','fetch','encode','sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study is not on the verified branch history')
    jobs = [(PARENT,'docs/project/bkl046-rendiconto-v392/finali/'+name,PARENT_ARCHIVE,name)
            for name in ('conoscenza-v392.json','rendiconto-v392.json')]
    jobs.append((STUDY,'docs/project/bkl046-m20-muse-sensibilita-spettrale1658-20261209/riscontro.json',
                 STUDY_ARCHIVE,'riscontro.json'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        (_,knowledge_raw,knowledge_pin),(_,ledger_raw,ledger_pin),(_,study_raw,study_pin) = pool.map(fetch,jobs)
    knowledge,ledger,study = map(json.loads,(knowledge_raw,ledger_raw,study_raw))
    if (ledger['knowledgeSha256'] != sha(knowledge_raw) or knowledge['finalKnowledgeAccepted'] or
            ledger['completeGithubTransferVerified'] or ledger['coverage']['scientificClosures'] != 0):
        raise ValueError('Predecessor scope differs')
    if (study['fiber'] != 1658 or study['pairedCases'] != 216 or len(study['cases']) != 216 or
            study['unpairedMinimumGap'] <= .06 or study['scientificClosure'] or study['covarianceMeasured']):
        raise ValueError('Spectral evidence does not meet the recorded scope')
    evidence = {'source':study_pin,'predecessors':[knowledge_pin,ledger_pin], 'fiber':1658,
                'pairedCases':216,'museRange':study['museRange'],'lvmRange':study['lvmRange'],
                'pairedGapRange':study['pairedGapRange'],'unpairedMinimumGap':study['unpairedMinimumGap'],
                'scope':'One aperture; model-free line integration with nominal centers; no spatial covariance or absolute cross-calibration.',
                'scientificClosure':False}
    axes = [dict(row,additionalEvidenceV393=evidence) if row['id']=='FILTER_COLOR/4' else row
            for row in ledger['axes']]
    if sum('additionalEvidenceV393' in row for row in axes) != 1 or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    next_knowledge = encode(dict(knowledge,schema='BKL046_KNOWLEDGE_INCREMENT_V393',baseVersion=392,
                                 parentSha256=sha(knowledge_raw),incrementV393=evidence))
    next_ledger = encode(dict(ledger,schema='BKL046_RESIDUAL_LEDGER_V393',previousLedgerSha256=sha(ledger_raw),
                              knowledgeSha256=sha(next_knowledge),axes=axes,reconciliationV393=evidence))
    output.mkdir()
    (output/'conoscenza-v393.json').write_bytes(next_knowledge)
    (output/'rendiconto-v393.json').write_bytes(next_ledger)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
