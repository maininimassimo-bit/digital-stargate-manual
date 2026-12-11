"""Reconcile three M20 diffuse background studies into the scientific ledger."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


PARENT='1e24a433e52eaf74425c4eeaf350f66d14135d35'
BASE=('BKL046-Rendiconto-v395-Covarianza-e-Rumore-20261209.zip',
      'c7ec529a78b492b8c449d51ca65b066561d6ec86d36c9e55f62a72d57150c5f9')
STUDIES={
    'scaledDonors':('63a965e15786adc6086153e3dba36a829fcb2bad','BKL046-M20-Fondo-Donatrici-Scala-20261209',
                    '597c0990c8f6492d64fd6d5a3f7f660850849d6316ed1946203bf2c246ea3f7b'),
    'blindMask':('039ce8ef9204b7ca02dbc19082c10382de882b37','BKL046-M20-Fondo-Maschera-Cieca-Griglia-20261209',
                 'fff38121a9f10ce71b397962cc992fd1a9b987fffd123cc8e437d8925d2b6bbf'),
    'realContrast':('72368ad0ff1276c50b9a894f640b535700084c04','BKL046-M20-Fondo-Contrasti-Reali-Stabilita-20261209',
                     '523f86c660edd919b20c423bb684d5a0569d313e52e41a5f4275f11c5daa94a1'),
}


def main(output):
    old=Path(__file__).resolve().parents[1]/'BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py'
    if sha256(old.read_bytes()).hexdigest()!='0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b':
        raise ValueError('Predecessor verifier differs')
    tools=runpy.run_path(str(old))
    gh,fetch,encode,sha=(tools[name] for name in ('gh','fetch','encode','sha'))
    prior=PARENT
    jobs=[(PARENT,'docs/project/bkl046-rendiconto-v395/finali/'+name,BASE,name)
          for name in ('conoscenza-v395.json','rendiconto-v395.json')]
    for commit,directory,archive_pin in STUDIES.values():
        relation=gh(f'compare/{prior}...{commit}')
        if relation['status']!='ahead' or relation['merge_base_commit']['sha']!=prior:
            raise ValueError('Study history differs')
        jobs.append((commit,f'docs/project/{directory.lower()}/riscontro.json',(directory+'.zip',archive_pin),'riscontro.json'))
        prior=commit
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources=list(pool.map(fetch,jobs))
    knowledge,ledger=(json.loads(item[1]) for item in sources[:2])
    if ledger['knowledgeSha256']!=sha(sources[0][1]) or knowledge['finalKnowledgeAccepted'] or ledger['completeGithubTransferVerified']:
        raise ValueError('Predecessor scope differs')
    studies={key:json.loads(item[1]) for key,item in zip(STUDIES,sources[2:],strict=True)}
    if any(item['scientificClosure'] for item in studies.values()) or ledger['coverage']['scientificClosures']!=0:
        raise ValueError('Unexpected scientific closure')
    donor=[row for row in studies['scaledDonors']['summary'] if row['size']==32 and row['mode']=='ellipse30' and row['rule']=='median']
    blind=studies['blindMask']['summary']
    real={key:row['stability']['affine'] for key,row in studies['realContrast']['ranks'].items()}
    if (len(donor)!=2 or [(row['jointUnscaled'],row['jointScaled']) for row in donor]!=[(5,13),(5,13)] or
            len(blind)!=12 or not studies['blindMask']['heldNightPerturbationControlPassed'] or
            {key:row['negativePairedMedianChange'] for key,row in real.items()}!={'broadR':6,'haContinuumResidual':3}):
        raise ValueError('Unexpected diffuse-background results')
    evidence={'predecessors':[item[2] for item in sources[:2]],
              'sources':{key:item[2] for key,item in zip(STUDIES,sources[2:],strict=True)},
              'scaledDonorFinerGridIsNotUniformlyBeneficial':True,'scaledDonorSelected32PixelStratum':donor,
              'blindProtectionResults':blind,'realContrastAffineOmissionSensitivity':real,
              'absoluteDiffuseFluxValidated':False,'scientificClosure':False}
    axes=[dict(row,additionalEvidenceV396=evidence) if row['id'] in
          {'DIFFUSE_BACKGROUND/1','DIFFUSE_BACKGROUND/2','DIFFUSE_BACKGROUND/3'} else row for row in ledger['axes']]
    if sum('additionalEvidenceV396' in row for row in axes)!=3 or not all(row['open'] for row in axes):
        raise ValueError('Unexpected scientific-axis status')
    kb=encode(dict(knowledge,schema='BKL046_KNOWLEDGE_INCREMENT_V396',baseVersion=395,
                   parentSha256=sha(sources[0][1]),incrementV396=evidence))
    report=encode(dict(ledger,schema='BKL046_RESIDUAL_LEDGER_V396',previousLedgerSha256=sha(sources[1][1]),
                       knowledgeSha256=sha(kb),axes=axes,reconciliationV396=evidence))
    output.mkdir()
    (output/'conoscenza-v396.json').write_bytes(kb)
    (output/'rendiconto-v396.json').write_bytes(report)


if __name__=='__main__':
    main(Path(sys.argv[1]))
