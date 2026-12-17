"""Check held-out spatial transfer of existing blank-aperture uncertainty models."""

from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np


PINS=('dc24a94ef041714587cfb0f3790177a6ff1322cff1f3c0efe8d1f842c2947c53',
      'b6b653bd29b5c7e02d35a3fee09af675042029523bf88bdc1141f1422ceda86e',
      '445d2a6d52a25dd930c8513f359b87f2c5fb6b4f15ac004ba2d26fe591713612')


def load(file,pin):
    raw=file.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f'Input fingerprint differs: {file.name}')
    return json.loads(raw)


def mad(values):
    return 1.4826*np.median(np.abs(values-np.median(values,axis=0)),axis=0)


def deviations(data,train):
    frame_sigma=data[:,:,3]
    local=np.sqrt(data[:,:,1:3].sum(axis=1))/3
    geom=data[:,:,1:3]/frame_sigma[:,:,None]**2
    global_prediction=np.sqrt((geom*np.median(frame_sigma[train],axis=0)[None,:,None]**2).sum(axis=1))/3
    if not ((local>0).all() and (global_prediction>0).all()):
        raise ValueError('Nonpositive predicted uncertainty')
    return local,global_prediction


def score(z):
    return {'robustStd':float(mad(z)),'median':float(np.median(z)),
            'p90Abs':float(np.quantile(np.abs(z),.9)),
            'normal90EmpiricalCoverage':float(np.mean(np.abs(z)<=1.6448536269514722))}


def field_folds(centers,data,paired,shape):
    h,w=shape
    quadrants=(centers[:,0]>=w/2).astype(int)+2*(centers[:,1]>=h/2).astype(int)
    measured=np.asarray(paired,dtype=float)
    mean=data[:,:,0].mean(axis=1)
    observed=np.column_stack((mean,measured[:,1]*np.sqrt(data[:,:,1].sum(axis=1))/3))
    results=[]
    diagnostics=[]
    for quadrant in range(4):
        test=quadrants==quadrant
        train=~test
        if test.sum()<40:
            raise ValueError('Sparse held-out quadrant')
        local,global_prediction=deviations(data,train)
        if not np.allclose(observed[:,0]/local[:,0],measured[:,0],rtol=0,atol=2e-10):
            raise ValueError('Mean/median probe ordering differs')
        z=np.column_stack((observed[:,0]/local[:,0],observed[:,0]/local[:,1],
                           observed[:,0]/global_prediction[:,0],observed[:,1]/local[:,0]))
        labels=('localCovariance','localDiagonal','globalCovariance','medianOverMeanModel')
        training=mad(z[train])
        calibrated=z/training
        results.append({'quadrant':quadrant,'testCount':int(test.sum()),'trainingCount':int(train.sum()),
                        'raw':{label:score(z[test,index]) for index,label in enumerate(labels)},
                        'scaledFromOtherQuadrants':{label:score(calibrated[test,index]) for index,label in enumerate(labels)}})
        diagnostics.append((centers[test],z[test]))
    return results,diagnostics


def bootstrap(folds,shape,width,seed):
    h,w=shape
    x=np.rint(np.linspace(.1*w,.9*w,21)).astype(int)
    y=np.rint(np.linspace(.1*h,.9*h,15)).astype(int)
    rng=np.random.default_rng(seed)
    deltas=[]
    for centers,z in folds:
        gx=np.searchsorted(x,centers[:,0]); gy=np.searchsorted(y,centers[:,1])
        if not (np.array_equal(x[gx],centers[:,0]) and np.array_equal(y[gy],centers[:,1])):
            raise ValueError('A saved probe is outside the frozen grid')
        cells=np.column_stack((gx//width,gy//width))
        _,inverse=np.unique(cells,axis=0,return_inverse=True)
        groups=[np.flatnonzero(inverse==index) for index in range(inverse.max()+1)]
        draws=[]
        for _ in range(2048):
            selection=np.concatenate([groups[index] for index in rng.integers(len(groups),size=len(groups))])
            dispersion=mad(z[selection])
            if (dispersion<=0).any():
                raise ValueError('Undefined bootstrap dispersion')
            magnitude=np.abs(np.log(dispersion))
            draws.append([magnitude[1]-magnitude[0],magnitude[2]-magnitude[0],magnitude[3]-magnitude[0]])
        deltas.append({'blocks':len(groups),'quantiles':np.quantile(draws,[.025,.5,.975],axis=0).tolist()})
    return deltas


def main(blank,median,geometry):
    blank,median,geometry=(load(file,pin) for file,pin in zip((blank,median,geometry),PINS,strict=True))
    if not median['empiricalInputAperturesExactlyReplayed']:
        raise ValueError('Median archive is not the fixed support replay')
    shape=geometry['shapeYX']
    channels={}
    for index,name in enumerate(('red','blue')):
        rows=blank['methods'][name]['probeCentersAndFrameFluxVariances']
        centers,data=(np.array(sequence) for sequence in zip(*rows,strict=True))
        if len(np.unique(centers,axis=0))!=len(rows):
            raise ValueError('Duplicate blank center')
        folds,diagnostics=field_folds(centers,data,median['results'][name]['empiricalProbeFluxesInAnalyticMeanStdUnits'],shape)
        channels[name]={'folds':folds,'bootstrap':{str(width):bootstrap(diagnostics,shape,width,25017+10*index+width)
                                                  for width in (2,3)}}
    return {'detectorSizeYX':shape,'bootstrapContrasts':['diagonalMinusLocalCovariance','wholeSensorMinusLocalCovariance',
             'medianMinusMeanWithLocalCovariance'],'channels':channels,
            'descriptiveBlockSensitivity':True,'independentExposureReplication':False,'nativeExecutions':0,'scientificClosure':False}


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True,allow_nan=False))
