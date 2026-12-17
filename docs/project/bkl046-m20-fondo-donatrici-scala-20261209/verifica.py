"""Qualify donor scaling on unmodified M20 cells outside the injected profile."""

from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


ENGINE='BKL046-ZTF-M20-Fondo-Diffuso-Maschera-Nota-20261207'
ENGINE_PIN='abca8b703840e4f8e58ad4b22143781f8f101aadcef0a8df07162067dd60cb8f'
REFERENCE_PIN='a842033ce40af3c3be9a6e0905381f5621744b999e5992ee7e8587167783eb03'
SITE='                        rows.append(dict(mode=mode,case=pattern,amplitude=amplitude,night=visit[0],'
CAPTURE='                        held_scaled(np,residual,design,original,hold,aperture,zero,masks,total,scores,size,mode,key,xs,ys)\n'


def pinned(file,pin):
    raw=file.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f'Archived input differs: {file.name}')
    return raw


def fit_weights(np,plane,donors,target,training,validation):
    if min(training.sum(),validation.sum())<16 or (training&validation).any():
        raise ValueError('Insufficient independent background split')
    slopes=[]
    for donor in donors:
        centered=donor-np.median(donor[training])
        scale=np.std(centered[training])
        if scale<=0:
            raise ValueError('Donor lacks spatial contrast')
        design=np.column_stack((plane,centered/scale))
        fit,_,rank,_=np.linalg.lstsq(design[training],target[training],rcond=None)
        plane_fit,_,plane_rank,_=np.linalg.lstsq(plane[training],(target-donor)[training],rcond=None)
        if rank!=design.shape[1] or plane_rank!=plane.shape[1]:
            raise ValueError('Donor slope not identified')
        slope=float(fit[-1]/scale)
        residual=target[validation]-(design@fit)[validation]
        unchanged=(target-donor)[validation]-(plane@plane_fit)[validation]
        slopes.append({'slope':slope,'scaledValidationRmse':float(np.sqrt(np.mean(residual**2))),
                       'unscaledValidationRmse':float(np.sqrt(np.mean(unchanged**2)))})
    return slopes


def main(root,work):
    source_path=root/ENGINE/'controlla.py'
    source=pinned(source_path,ENGINE_PIN).decode('utf-8-sig')
    reference=json.loads(pinned(root/ENGINE/'riscontro.json',REFERENCE_PIN))
    if source.count(SITE)!=1 or not reference['maskUsesKnownInjection'] or reference['productionRuleQualified']:
        raise ValueError('Known-mask source differs')
    details=[]

    def held_scaled(np,residual,design,original,hold,aperture,zero,masks,total,scores,size,mode,key,xs,ys):
        trainable=~masks['threeSigma']
        cells=np.rint((xs-xs.min())/size).astype(int)+np.rint((ys-ys.min())/size).astype(int)
        donors=original[[i for i in range(len(original)) if i!=hold]]
        target=original[hold]
        metrics={}
        for parity in (0,1):
            training=trainable&(cells%2==parity)
            validation=trainable&~training
            diagnostics=fit_weights(np,design,donors,target,training,validation)
            slopes=np.array([row['slope'] for row in diagnostics])
            # A nonpositive scale is an abstention, and is retained in the report.
            if not (slopes>0).all():
                metrics[str(parity)]={'evaluated':False,'donorFits':diagnostics}
                continue
            variants={}
            for rule,combine in [('median',np.median),('mean',np.mean)]:
                results={}
                for label,model in [('unscaled',combine(donors,axis=0)),('scaled',combine(slopes[:,None]*donors,axis=0))]:
                    differential=target-model
                    baseline=residual(differential,design,zero)
                    masked=residual(differential,design,masks['threeSigma'])
                    if baseline is None or masked is None:
                        raise ValueError('Archived mask lacks fit support')
                    offset=float((masked-baseline)[aperture].sum()/total)
                    results[label]={'offset':offset,'joint':bool(scores['threeSigma']['recoveredSignal'] and abs(offset)<=.05)}
                variants[rule]=results
            metrics[str(parity)]={'evaluated':True,'trainingCells':int(training.sum()),'validationCells':int(validation.sum()),
                                  'donorFits':diagnostics,'backgroundOffsets':variants}
        details.append({'size':size,'mode':mode,'case':key,'split':metrics})

    namespace={'__name__':'m20_donor_scale','held_scaled':held_scaled}
    exec(compile(source.replace(SITE,CAPTURE+SITE),str(source_path),'exec'),namespace)
    if namespace['main'](root,work)!=reference:
        raise ValueError('Archived M20 injection endpoints did not replay')
    summary=[]
    for size in (32,16):
        for mode in ('ellipse30','ellipse120','circle'):
            for split in ('0','1'):
                all_rows=[row['split'][split] for row in details if row['size']==size and row['mode']==mode]
                retained=[row for row in all_rows if row['evaluated']]
                for rule in ('median','mean'):
                    joined=[row['backgroundOffsets'][rule] for row in retained]
                    fits=[item for row in all_rows for item in row['donorFits']]
                    summary.append({'size':size,'mode':mode,'split':int(split),'rule':rule,'cases':len(all_rows),
                                    'evaluated':len(retained),'nonpositiveScaleCases':len(all_rows)-len(retained),
                                    'slopeSpan':[min(item['slope'] for item in fits),max(item['slope'] for item in fits)],
                                    'donorValidationRmseImproved':sum(item['scaledValidationRmse']<item['unscaledValidationRmse'] for item in fits),
                                    'donorValidationFits':len(fits),
                                    'jointUnscaled':sum(row['unscaled']['joint'] for row in joined),
                                    'jointScaled':sum(row['scaled']['joint'] for row in joined),
                                    'medianAbsoluteOffsetUnscaled':median(abs(row['unscaled']['offset']) for row in joined) if joined else None,
                                    'medianAbsoluteOffsetScaled':median(abs(row['scaled']['offset']) for row in joined) if joined else None})
    return {'knownInjectionMask':True,'fitNeverUsesInjectedValues':True,'checkerboardHoldout':True,
            'archivedInjectionEndpointsReplayed':True,'summary':summary,'details':details,
            'nativeExecutions':0,'scientificClosure':False}


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True,allow_nan=False))
