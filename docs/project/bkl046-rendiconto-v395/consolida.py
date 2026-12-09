"""Reconcile the independent aperture and joint stellar checks into BKL-046."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT='a436f39fbf789a085f8c3be90f91bd8a30bbc586'
BASE=('BKL046-Rendiconto-v394-Controllo-Campo-M20-20261209.zip',
      'f0595daa93b3ddef5920b16ec0e5ef8c396a7a8a743a3a9d8deff48cff6ded9b')
STUDIES={
    'quadrants':('a7afc2f583598b6e0a8fb134142b98a7670dc333','BKL046-M51-Rumore-Covarianza-Quadranti-20261209',
                 '03ba92ac7d55e5dd0b04cc57b72a804a6fa1b72f7aa4b9b1bf6a3a9b32f22f23'),
    'transfer':('5b05af82b907795991675f9a1a4468b35472a4e4','BKL046-Rumore-Covarianza-Trasferimento-Serie-20261209',
                '423f412d6cadbdc5c01ac0146987c7b2791942f57362a322e2612fad243f695c'),
    'canonAperture':('cf3d1de01aa5fe90524da314dd8d15c62690b5c7','BKL046-Rumore-Canon-Apertura-Circolare-20261209',
                     '319d8a64e37177ef46c44639d7ffc8ecc2dba0197afe7db41b1089ca59e09115'),
    'jointStars':('f45c3f9b0077c525f7de2fc2718825697495ea80','BKL046-M51-Rumore-Stellare-Congiunto-20261209',
                  '30bc140e72bc618055fd386cf0e5673fcfb82412c4e988bfa23a061fa0d643c3'),
}


def main(output):
    old=Path(__file__).resolve().parents[1]/'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(old.read_bytes()).hexdigest()!='0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools=runpy.run_path(str(old))
    gh,fetch,encode,sha=(tools[name] for name in ('gh','fetch','encode','sha'))
    prior=PARENT
    jobs=[(PARENT,'docs/project/bkl046-rendiconto-v394/finali/'+name,BASE,name)
          for name in ('conoscenza-v394.json','rendiconto-v394.json')]
    for commit,directory,archive_pin in STUDIES.values():
        relation=gh(f'compare/{prior}...{commit}')
        if relation['status']!='ahead' or relation['merge_base_commit']['sha']!=prior:
            raise ValueError('Study history differs')
        jobs.append((commit,f'docs/project/{directory.lower()}/riscontro.json',(directory+'.zip',archive_pin),'riscontro.json'))
        prior=commit
    with ThreadPoolExecutor(max_workers=6) as pool:
        sources=list(pool.map(fetch,jobs))
    knowledge,ledger=(json.loads(item[1]) for item in sources[:2])
    if ledger['knowledgeSha256']!=sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    studies={key:json.loads(item[1]) for key,item in zip(STUDIES,sources[2:],strict=True)}
    if any(item['scientificClosure'] for item in studies.values()) or ledger['coverage']['scientificClosures']!=0:
        raise ValueError('Unexpected scientific closure')
    folds=[fold for channel in studies['quadrants']['channels'].values() for fold in channel['folds']]
    canon=studies['canonAperture']['summary']
    transfer=studies['transfer']['variantsCompared']
    joint=studies['jointStars']['models']
    if len(folds)!=8 or len(canon)!=20 or len(transfer)!=10 or studies['jointStars']['independentContrastDimensions']!=2:
        raise ValueError('Evidence counts differ from the verified scope')
    span=lambda values:[min(values),max(values)]
    evidence={'predecessors':[item[2] for item in sources[:2]],
              'sources':{key:item[2] for key,item in zip(STUDIES,sources[2:],strict=True)},
              'm51HeldOutQuadrants':8,
              'm51CovarianceStdRange':span([fold['raw']['localCovariance']['robustStd'] for fold in folds]),
              'canonGeometryCases':20,
              'canonSharedStdRange':span([row['medianPairRobustStdSharedThenDiagonal'][0] for row in canon]),
              'canonDiagonalStdRange':span([row['medianPairRobustStdSharedThenDiagonal'][1] for row in canon]),
              'm51EmpiricalFactorNotPortableAcrossApertures':True,
              'm51HeldOutStars':studies['jointStars']['starsHeldOut'],
              'm51JointOutsideNominal95':{'background':joint['backgroundOnly']['heldOutOutsideNominal95'],
                                          'withPhotonNoise':joint['central']['heldOutOutsideNominal95']},
              'independentNativeReplication':False,'scientificClosure':False}
    axes=[dict(row,additionalEvidenceV395=evidence) if row['id'] in {'NOISE_FLUX/1','NOISE_FLUX/3'} else row
          for row in ledger['axes']]
    if sum('additionalEvidenceV395' in row for row in axes)!=2 or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb=encode(dict(knowledge,schema='BKL046_KNOWLEDGE_INCREMENT_V395',baseVersion=394,
                   parentSha256=sha(sources[0][1]),incrementV395=evidence))
    report=encode(dict(ledger,schema='BKL046_RESIDUAL_LEDGER_V395',previousLedgerSha256=sha(sources[1][1]),
                       knowledgeSha256=sha(kb),axes=axes,reconciliationV395=evidence))
    output.mkdir()
    (output/'conoscenza-v395.json').write_bytes(kb)
    (output/'rendiconto-v395.json').write_bytes(report)


if __name__=='__main__':
    main(Path(sys.argv[1]))
