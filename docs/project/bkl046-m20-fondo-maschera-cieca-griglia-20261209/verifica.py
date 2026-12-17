"""Evaluate frozen donor-only protection at finer ZTF grid scales."""

import ast
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


ENGINE='BKL046-ZTF-M20-Fondo-Diffuso-Maschera-Nota-20261207'
ENGINE_PIN='abca8b703840e4f8e58ad4b22143781f8f101aadcef0a8df07162067dd60cb8f'
REFERENCE_PIN='a842033ce40af3c3be9a6e0905381f5621744b999e5992ee7e8587167783eb03'
MASK_ENGINE_PIN='a752a5529011ba4c84ac100fecc316bcdbdfab06ade54b1edc89edf3310c561e'
SITE='                        rows.append(dict(mode=mode,case=pattern,amplitude=amplitude,night=visit[0],'
CAPTURE='                        held_mask(np,residual,design,original,hold,aperture,zero,masks,total,scores,size,mode,key,xs,ys,delta)\n'


def pinned(file,pin):
    raw=file.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f'Archived input differs: {file.name}')
    return raw


def donor_mask(np,original,hold,design,x,y,size,steps):
    train=np.delete(original,hold,axis=0)
    levels=train-(design@np.linalg.lstsq(design,train.T,rcond=None)[0]).T
    centered=levels-np.median(levels,axis=1,keepdims=True)
    scale=1.4826*np.median(np.abs(centered),axis=1)
    if len(train)!=3 or not (scale>0).all():
        raise ValueError('Frozen donor rule is undefined')
    raw_mask=(centered/scale[:,None]>2).sum(axis=0)>=2
    indices={(a,b):i for i,(a,b) in enumerate(zip(x,y,strict=True))}
    neighbors=[np.array([indices[neighbor] for neighbor in
        ((a,b),(a-size,b),(a+size,b),(a,b-size),(a,b+size)) if neighbor in indices])
        for a,b in zip(x,y,strict=True)]
    expanded=raw_mask
    for _ in range(steps):
        expanded=np.array([expanded[group].any() for group in neighbors])
    return raw_mask,expanded


def main(root,work):
    path=root/ENGINE/'controlla.py'
    source=pinned(path,ENGINE_PIN).decode('utf-8-sig')
    reference=json.loads(pinned(root/ENGINE/'riscontro.json',REFERENCE_PIN))
    mask_source=root/'BKL046-ZTF-Filamenti-Maschera-Da-Altre-Notti-20261207'/'maschera.py'
    mask_tree=ast.parse(pinned(mask_source,MASK_ENGINE_PIN))
    frozen_rule=next(node for node in mask_tree.body if isinstance(node,ast.FunctionDef) and node.name=='three_night_masks')
    if source.count(SITE)!=1:
        raise ValueError('Archived injection hook differs')
    details=[]
    mask_cache={}

    def held_mask(np,residual,design,original,hold,aperture,zero,masks,total,scores,size,mode,key,x,y,delta):
        baseline=original[hold]
        donors=np.delete(original,hold,axis=0)
        differential=baseline-np.median(donors,axis=0)
        blank=residual(differential,design,zero)
        if blank is None:
            raise ValueError('Unmasked comparison is undefined')
        variants={}
        for label,steps in [('oneCell',1),('64Pixels',64//size)]:
            cache_key=size,hold,steps
            if cache_key not in mask_cache:
                core,mask=donor_mask(np,original,hold,design,x,y,size,steps)
                # The original 64-pixel implementation run on scaled coordinates
                # must give the same one-cell mask on the finer grid.
                namespace={'np':np}
                exec(compile(ast.Module(body=[frozen_rule],type_ignores=[]),str(mask_source),'exec'),namespace)
                known=namespace['three_night_masks'](original,design,x*64/size,y*64/size)[hold]
                if steps==1 and not np.array_equal(mask,known):
                    raise ValueError('One-cell mask differs from the frozen rule')
                altered=original.copy()
                altered[hold]+=500*np.cos(x)
                if not np.array_equal(mask,donor_mask(np,altered,hold,design,x,y,size,steps)[1]):
                    raise ValueError('Held-night pixels entered their own mask')
                mask_cache[cache_key]=core,mask
            core,mask=mask_cache[cache_key]
            response=residual(delta,design,mask)
            off=residual(differential,design,mask)
            info={'protectedCells':int(mask.sum()),'coreCells':int(core.sum()),
                  'protectedApertureCells':int((mask&aperture).sum())}
            if response is None or off is None:
                variants[label]=dict(info,measured=False)
                continue
            flux=float(response[aperture].sum()/total)
            l2=float(np.linalg.norm((response-delta)[aperture])/np.linalg.norm(delta[aperture]))
            offset=float((off-blank)[aperture].sum()/total)
            variants[label]=dict(info,measured=True,flux=flux,l2=l2,offset=offset,
                                 joint=bool(abs(flux-1)<=.05 and l2<=.05 and abs(offset)<=.05))
        details.append({'size':size,'mode':mode,'case':key,'knownMaskRecoversSignal':scores['threeSigma']['recoveredSignal'],
                        'apertureCells':int(aperture.sum()),'donorOnlyMasks':variants})

    namespace={'__name__':'m20_donor_mask_finer_grid','held_mask':held_mask}
    exec(compile(source.replace(SITE,CAPTURE+SITE),str(path),'exec'),namespace)
    if namespace['main'](root,work)!=reference:
        raise ValueError('Archived injection endpoints did not replay')
    summary=[]
    for size in (32,16):
        for mode in ('ellipse30','ellipse120','circle'):
            cohort=[row for row in details if row['size']==size and row['mode']==mode]
            for label in ('oneCell','64Pixels'):
                all_rows=[row['donorOnlyMasks'][label] for row in cohort]
                measured=[row for row in all_rows if row['measured']]
                summary.append({'size':size,'mode':mode,'mask':label,'cases':len(all_rows),'measured':len(measured),
                                'joint':sum(row['joint'] for row in measured),
                                'medianFlux':median(row['flux'] for row in measured) if measured else None,
                                'medianProtectedApertureCells':median(row['protectedApertureCells'] for row in all_rows),
                                'knownMaskSignalOnly':sum(row['knownMaskRecoversSignal'] for row in cohort)})
    return {'heldNightPerturbationControlPassed':True,'previousEndpointsReplayed':True,
            'maskUsesInjectedValues':False,'fixedLegacyThresholdAndConsensus':True,
            'summary':summary,'detail':details,'nativeExecutions':0,'scientificClosure':False}


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True,allow_nan=False))
