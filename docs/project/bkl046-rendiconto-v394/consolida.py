"""Reconcile the seven-aperture M20 comparison into the BKL-046 ledger."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT='7bbd336f2247e77f001202466e4bfd9faebb7a5c'
FOOTPRINT='fcaa18bdfa63d941af12645b4f4d4adaf86aef32'
CALIBRATION='c9fb4809ef2c2796383f202661c4ca874a24fd62'
ARCHIVE=('BKL046-Rendiconto-v393-Sensibilita-Spettrale-M20-20261209.zip',
         'eec5062293091f1fa3d0d9f16a425520fe3d5672a73e38d2703a87376c5cc117')
ARCHIVE_APERTURES=('BKL046-M20-MUSE-LVM-Copertura-Estesa-20261209.zip',
                   '9cbbefbd495f1702433c6a607070e847e4683916a8f09885aa96246b6e15dc60')
ARCHIVE_CALIBRATION=('BKL046-M20-MUSE-LVM-Fattore-Comune-20261209.zip',
                     'bd859b6e8eb48ccce04eeffc854b8b6f6819f19a2189cf630285b7a581eb27b8')


def main(output):
    helper=Path(__file__).resolve().parents[1]/'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(helper.read_bytes()).hexdigest()!='0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools=runpy.run_path(str(helper))
    gh,fetch,encode,sha=(tools[name] for name in ('gh','fetch','encode','sha'))
    for before,after in [(PARENT,FOOTPRINT),(FOOTPRINT,CALIBRATION)]:
        result=gh(f'compare/{before}...{after}')
        if result['status']!='ahead' or result['merge_base_commit']['sha']!=before:
            raise ValueError('Study history differs')
    leaves=[(PARENT,'docs/project/bkl046-rendiconto-v393/finali/'+name,ARCHIVE,name)
            for name in ('conoscenza-v393.json','rendiconto-v393.json')]
    leaves.extend([
        (FOOTPRINT,'docs/project/bkl046-m20-muse-lvm-copertura-estesa-20261209/misure-finali.json',ARCHIVE_APERTURES,'misure-finali.json'),
        (CALIBRATION,'docs/project/bkl046-m20-muse-lvm-fattore-comune-20261209/riscontro.json',ARCHIVE_CALIBRATION,'riscontro.json'),
    ])
    with ThreadPoolExecutor(max_workers=4) as pool:
        sources=list(pool.map(fetch,leaves))
    knowledge,ledger,apertures,calibration=[json.loads(raw) for _,raw,_ in sources]
    knowledge_raw=sources[0][1]
    ledger_raw=sources[1][1]
    if (ledger['knowledgeSha256']!=sha(knowledge_raw) or knowledge['finalKnowledgeAccepted'] or
            ledger['completeGithubTransferVerified'] or ledger['coverage']['scientificClosures']!=0):
        raise ValueError('Predecessor scope differs')
    outcome=calibration['calibration']
    if (apertures['measuredNewApertures']!=6 or not apertures['control']['measured'] or
            apertures['scientificClosure'] or calibration['scientificClosure'] or
            calibration['interEpochPairs']!=44 or calibration['positiveInterEpochOverlaps'] or
            outcome['commonFactor']['nonempty'] or not outcome['leaveOneOutAllDisjoint']):
        raise ValueError('Coverage or comparison differs from verified scope')
    signs={year:[row['nominalGap'] for row in apertures['apertures'] if row['cube'][4:8]==year]
           for year in ('2016','2023')}
    if len(signs['2016'])!=3 or len(signs['2023'])!=3 or min(signs['2016'])<=0 or max(signs['2023'])>=0:
        raise ValueError('Observed sign pattern differs')
    evidence={'sources':[pin for _,_,pin in sources], 'measuredNewApertures':6,'controlFiber':1658,
              'gapRangesByObservationYear':{year:[min(series),max(series)] for year,series in signs.items()},
              'interEpochPairs':44,'positiveInterEpochOverlaps':0,
              'closestInterEpochPair':calibration['closestInterEpochPair'],
              'commonFactorCompatible':False,'commonAdditiveCorrectionCompatible':outcome['commonAdditiveCorrection']['nonempty'],
              'optimisticMinimaxRelativeResidual':outcome['optimisticMinimaxRelativeResidual'],
              'note':'Position and epoch are confounded. Sensitivity intervals cover tested measurement choices, not statistical uncertainty.',
              'scientificClosure':False}
    axes=[dict(row,additionalEvidenceV394=evidence) if row['id']=='FILTER_COLOR/4' else row
          for row in ledger['axes']]
    if sum('additionalEvidenceV394' in row for row in axes)!=1 or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    knowledge_bytes=encode(dict(knowledge,schema='BKL046_KNOWLEDGE_INCREMENT_V394',baseVersion=393,
                                parentSha256=sha(knowledge_raw),incrementV394=evidence))
    ledger_bytes=encode(dict(ledger,schema='BKL046_RESIDUAL_LEDGER_V394',previousLedgerSha256=sha(ledger_raw),
                             knowledgeSha256=sha(knowledge_bytes),axes=axes,reconciliationV394=evidence))
    output.mkdir()
    (output/'conoscenza-v394.json').write_bytes(knowledge_bytes)
    (output/'rendiconto-v394.json').write_bytes(ledger_bytes)


if __name__=='__main__':
    main(Path(sys.argv[1]))
