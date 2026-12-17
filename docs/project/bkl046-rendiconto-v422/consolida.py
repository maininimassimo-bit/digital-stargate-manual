"""Reconcile the verified Canon 40D same-night CFA phase transfer results without promoting any scientific axis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT = '40a6cd9b1fef3cf732bb5eef75cea18058796850'
STUDY = '7ddc5cd05424e6e219217db3a5fbc22bffe9edee'
PARENT_ARCHIVE = ('BKL046-Rendiconto-v421-Confronto-Tre-Coppie-20261209.zip',
                  '9ef96166edacbaf788b9cb44660ca75b6fd080fae1706a94bcd9cf08a518f324')
STUDY_ARCHIVE = ('BKL046-M42-CFA-Fase-Trasferimento-Riscontro-20261209.zip',
                 '693e422c8a9b91c34a684ed545ea4ab851539c878e36aa766c63481b7ed0b1ed')


def main(output):
    helper = Path(__file__).resolve().parents[1] / 'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest() != '0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools = runpy.run_path(str(helper))
    gh, fetch, encode, sha = (tools[name] for name in ('gh', 'fetch', 'encode', 'sha'))
    relation = gh(f'compare/{PARENT}...{STUDY}')
    if relation['status'] != 'ahead' or relation['merge_base_commit']['sha'] != PARENT:
        raise ValueError('Study history differs')
    jobs = [(PARENT, f'docs/project/bkl046-rendiconto-v421/finali/{name}', PARENT_ARCHIVE, name)
            for name in ('conoscenza-v421.json', 'rendiconto-v421.json')]
    jobs.append((STUDY, 'docs/project/bkl046-m42-cfa-fase-trasferimento-temporale-20261209/riscontro/riscontro.json',
                 STUDY_ARCHIVE, 'riscontro.json'))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(fetch, jobs))
    knowledge, ledger, study = (json.loads(row[1]) for row in sources)
    if ledger['knowledgeSha256'] != sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    directions = study['directions']
    if (study['nativeExecutions'] or study['scientificClosure'] or not study['baselineReproduced']
            or study['nights'] != 1 or study['raws'] != 16 or study['heldOutStars'] != 24
            or set(directions) != {'firstToLast', 'lastToFirst'}
            or any(row['designRank'] != 4 or
                   not (row['paired']['canon40dPreviousBlock']['starBootstrap95Mag2'][0] < 0 <
                        row['paired']['canon40dPreviousBlock']['starBootstrap95Mag2'][1])
                   for row in directions.values())):
        raise ValueError('Unexpected same-night CFA phase results')
    evidence = {'source': sources[2][2], 'predecessors': [row[2] for row in sources[:2]], 'cfaPhaseTransferWithinNight': study,
                'independentNewExposures': 0, 'nativeExecutions': 0, 'scientificClosure': False}
    targets = {'CFA_DITHER_DRIZZLE/1', 'NOISE_FLUX/1'}
    axes = [dict(row, additionalEvidenceV422=evidence) if row['id'] in targets else row for row in ledger['axes']]
    if sum('additionalEvidenceV422' in row for row in axes) != len(targets) or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb = encode(dict(knowledge, schema='BKL046_KNOWLEDGE_INCREMENT_V422', baseVersion=421,
                     parentSha256=sha(sources[0][1]), incrementV422=evidence))
    report = encode(dict(ledger, schema='BKL046_RESIDUAL_LEDGER_V422', previousLedgerSha256=sha(sources[1][1]),
                         knowledgeSha256=sha(kb), axes=axes, reconciliationV422=evidence))
    output.mkdir()
    (output / 'conoscenza-v422.json').write_bytes(kb)
    (output / 'rendiconto-v422.json').write_bytes(report)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
