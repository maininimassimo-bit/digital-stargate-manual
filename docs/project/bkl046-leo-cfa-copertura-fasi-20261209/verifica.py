"""Measure local Square CFA support on observed and repeated subpixel phases."""
from hashlib import sha256
import json
from pathlib import Path
import runpy

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
SCALE = 2
EPSILON = 1e-12
BANDS = ('R','G','B','RGB')
PHASES = ((0,0),(1,0),(0,1),(1,1))
COLORS = (0,1,1,2)


def exact(relative, pin):
    leaf = ROOT / relative
    data = leaf.read_bytes()
    if sha256(data).hexdigest() != pin:
        raise ValueError(f'Input differs: {leaf.name}')
    return leaf,data


def axis_support(phase, shifts, width):
    """Lengths of the intersections between periodic drops and output cells."""
    starts = np.arange(2*SCALE)/SCALE-.5
    centers = phase + 2*np.arange(-2,3) - np.remainder(shifts[...,None],2)
    left = np.maximum(centers[...,None]-width/2,starts)
    right = np.minimum(centers[...,None]+width/2,starts+1/SCALE)
    return np.maximum(0,right-left).sum(axis=-2)


def coverage(shifts, width):
    area = np.zeros((*shifts.shape[:-1],3,2*SCALE,2*SCALE))
    for (x,y),band in zip(PHASES,COLORS,strict=True):
        ax = axis_support(x,shifts[...,0],width)
        ay = axis_support(y,shifts[...,1],width)
        area[...,band,:,:] += ay[...,None]*ax[...,None,:]
    return area > EPSILON


def measure(shifts,width):
    support = coverage(shifts,width)
    counts = support.sum(axis=1)
    first = (counts>=1).mean(axis=(-2,-1))
    all_three = (counts==3).mean(axis=(-2,-1))
    return np.column_stack((first,np.all(counts>=1,axis=1).mean(axis=(-2,-1)))), np.column_stack(
        (all_three,np.all(counts==3,axis=1).mean(axis=(-2,-1))))


def summary(sample,repeated):
    differences = sample-repeated
    return {band:{'meanCoverage':float(sample[:,i].mean()),'meanRepeated':float(repeated[:,i].mean()),
        'differenceMinMedianMax':np.quantile(differences[:,i],[0,.5,1]).tolist(),
        'increasedPositions':int((differences[:,i]>EPSILON).sum()),
        'decreasedPositions':int((differences[:,i]<-EPSILON).sum())}
        for i,band in enumerate(BANDS)}


def verify_controls():
    zero = np.zeros((1,3,2))
    aligned, unanimous = measure(zero,1)
    np.testing.assert_array_equal(aligned,[[.25,.5,.25,0]])
    np.testing.assert_array_equal(unanimous,aligned)
    moved = np.asarray([[[0,0],[1,0],[0,1]]])
    np.testing.assert_array_equal(coverage(moved,1),coverage(moved+2,1))
    diverse, all_three = measure(moved,1)
    np.testing.assert_array_equal(diverse,[[.75,1,.75,.5]])
    np.testing.assert_array_equal(all_three,[[0,0,0,0]])


def model_and_data():
    _,raw = exact('BKL046-Leo-Gaia-20261203/riscontro.json',
        '91015d01fe823bce12ecbbbf678248abec44eef0394e547625197e8a6f3db195')
    leo = json.loads(raw)
    source,_ = exact('BKL046-M51-registrazione-comune-20261203/verifica.py',
        '5ac6924656d1476deb3ecdbd0450dd907bf31f2aa420aae121f180cd195d8436')
    fit = runpy.run_path(str(source))['fit_transform']
    frames = [row['gaiaCentroidsNativeXY'] for row in leo['frames']]
    stars = sorted(set.intersection(*(set(frame['test']) for frame in frames)))
    if set(stars) != set(map(str,leo['heldOutIdsCommonToThreeFrames'])) or len(stars) != 53:
        raise ValueError('Held-out identities differ')
    measured = np.asarray([[frame['test'][star] for star in stars] for frame in frames])
    first = measured[0]
    predicted = [first]
    for frame,report in zip(frames[1:],leo['relativeToFirst'],strict=True):
        train = sorted(set(frames[0]['train']) & set(frame['train']))
        if len(train) != report['training'] or set(train) & set(stars):
            raise ValueError('Registration training partition differs')
        A,b = fit(np,np.asarray([frames[0]['train'][s] for s in train]),
                  np.asarray([frame['train'][s] for s in train]),'similarity')
        predicted.append(first@A+b)
    return (measured-first).transpose(1,0,2), (np.asarray(predicted)-first).transpose(1,0,2)


def main():
    verify_controls()
    measured,predicted = model_and_data()
    results = {}
    for width in (.7,1.):
        union_repeated,all_repeated = measure(np.zeros_like(measured),width)
        union_meas,all_meas = measure(measured,width)
        union_pred,all_pred = measure(predicted,width)
        results[str(width)] = {'measuredUnion':summary(union_meas,union_repeated),
            'measuredThreePoses':summary(all_meas,all_repeated),
            'predictedUnion':summary(union_pred,union_repeated),
            'predictedThreePoses':summary(all_pred,all_repeated),
            'localDifferenceFromMeasured':{'union':np.abs(union_pred-union_meas).mean(axis=0).tolist(),
                                           'threePoses':np.abs(all_pred-all_meas).mean(axis=0).tolist()}}
    print(json.dumps({'protocol':'BKL046_LEO_CFA_OBSERVED_PHASE_COVERAGE_V1', 'heldOutStars':len(measured),
        'threeFramesFromOneNight':True,'outputScale':SCALE,'bandsInErrorVectors':BANDS,'results':results,
        'localTranslationOnly':True,'detectorMasksApplied':False,'nativeExecutions':0,
        'scientificClosure':False},sort_keys=True,allow_nan=False))


if __name__ == '__main__':
    main()
