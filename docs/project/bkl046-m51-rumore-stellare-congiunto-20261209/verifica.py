"""Evaluate joint colour changes across the three correlated M51 pair contrasts."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import numpy as np


DRIVER='ccd865bc76422fe32553f45e6a2815ce9d6a407bda3cb4333ae16b0488dc39dd'
REFERENCE='e961a366f60480cd670a2218122af71ba09c0bac6343701fb66f8e5fb6e3b5de'
LIMIT=-2*np.log(.05)
P90=-2*np.log(.1)


def fit_location(values,precision):
    total=precision.sum(axis=0)
    target=np.einsum('kij,kj->i',precision,values)
    return np.linalg.solve(total,target),np.linalg.inv(total)


def distance(values,center,covariance,offset_covariance):
    delta=values-center
    solve=np.linalg.solve(covariance+offset_covariance,delta[...,None])[...,0]
    return np.einsum('ni,ni->n',delta,solve)


def evaluate(values,variance,nfit,seed):
    # Contrast 2-1 and 3-1 share frame 1. Contrast 3-2 is their difference.
    basis=np.array([[-1.,1.,0.],[-1.,0.,1.]])
    covariances=np.einsum('ik,ks,jk->sij',basis,variance,basis)
    np.testing.assert_allclose(covariances[:,0,1],variance[0],rtol=0,atol=0)
    train,test=values[:nfit],values[nfit:]
    train_cov,test_cov=covariances[:nfit],covariances[nfit:]
    training_precision=np.linalg.inv(train_cov)
    center,offset_cov=fit_location(train,training_precision)
    q=distance(test,center,test_cov,offset_cov)
    self_q=distance(train,center,train_cov,0.)
    # Calibrate an empirical common inflation on training stars alone. Two
    # fitted offsets consume two degrees of freedom in the training sum.
    scale=float(np.sqrt(self_q.sum()/(2*(nfit-1))))
    rng=np.random.default_rng(seed)
    rows=[]
    for _ in range(2048):
        training=rng.integers(nfit,size=nfit)
        held=rng.integers(len(test),size=len(test))
        location,uncertainty=fit_location(train[training],training_precision[training])
        replicate=distance(test[held],location,test_cov[held],uncertainty)
        rows.append((np.mean(replicate>LIMIT),np.quantile(replicate,.9)/P90))
    return {'relativeOffsetsMag':center.tolist(),'trainingInflationFactor':scale,
            'heldOutMedianSquaredDistance':float(np.median(q)),
            'heldOutP90SquaredDistanceOverNominal':float(np.quantile(q,.9)/P90),
            'heldOutOutsideNominal95':int((q>LIMIT).sum()),
            'heldOutOutside95AfterTrainingInflation':int((q/scale**2>LIMIT).sum()),
            'bootstrapOutsideFractionThenP90RatioQuantiles':np.quantile(rows,[.025,.5,.975],axis=0).tolist()}


def main(root,previous):
    driver=previous/'verifica.py'
    reference=previous/'riscontro.json'
    for path,pin in ((driver,DRIVER),(reference,REFERENCE)):
        if sha256(path.read_bytes()).hexdigest()!=pin:
            raise ValueError(f'Archived source differs: {path.name}')
    frozen=runpy.run_path(str(driver))
    data=frozen['load'](root)
    ids=data['split']['fitIds']+data['split']['testIds']
    frames=data['direct']['frames']
    nfit=29
    if len(set(ids))!=58 or len(frames)!=3 or len(data['split']['fitIds'])!=nfit:
        raise ValueError('Frozen stellar cohort differs')
    color=np.array([[frame['stars'][star]['blueMinusRedMag'] for star in ids] for frame in frames])
    values=np.column_stack((color[1]-color[0],color[2]-color[0]))
    np.testing.assert_allclose(values[:,1]-values[:,0],color[2]-color[1],rtol=0,atol=1e-14)
    measurements=np.array([[[[frame['stars'][star]['channels'][channel][field]
        for field in ('signalDN','sampleCount','backgroundOnlySNR')] for channel in ('red','blue')]
        for star in ids] for frame in frames])
    nominal=json.loads(reference.read_bytes())['models']
    results={}
    for name in ('p10Bound','central','p90Bound'):
        gain=np.asarray(nominal[name]['gainElectronsPerDnRedThenBlue'])
        sky,total=frozen['sigma_model'](np,measurements,gain,40)
        if name=='central':
            results['backgroundOnly']=evaluate(values,sky,nfit,51029)
        results[name]=evaluate(values,total,nfit,51029)
    return {'schema':'BKL046_M51_JOINT_STELLAR_NOISE_V1','independentContrastDimensions':2,
            'starsTraining':nfit,'starsHeldOut':len(ids)-nfit,'sharedReferenceFrameCovarianceIncluded':True,
            'fitAndTestStarsKeptDisjoint':True,'models':results,'sameThreeExposures':True,
            'bootstrapDescriptiveNotInstrumentRepeat':True,'nativeExecutions':0,'scientificClosure':False}


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True,allow_nan=False))
