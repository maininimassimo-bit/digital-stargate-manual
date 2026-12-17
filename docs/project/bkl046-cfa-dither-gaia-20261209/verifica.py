"""Measure same-phase dither separation and sensitivity to registration residuals."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import runpy

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
MIN_SEPARATION = 0.5
EDGES = list(combinations(range(3),2))


def exact(relative, digest):
    leaf = ROOT / relative
    content = leaf.read_bytes()
    if sha256(content).hexdigest() != digest:
        raise ValueError(f'Input differs: {leaf.name}')
    return leaf, content


def distances(delta):
    """Same Bayer phase recurs every two native pixels in either direction."""
    shortest = np.remainder(delta+1, 2)-1
    return np.linalg.norm(shortest, axis=-1)


def check_geometry():
    np.testing.assert_array_equal(distances(np.array([[0,0],[2,4],[-2,6]])), [0,0,0])
    np.testing.assert_allclose(distances(np.array([[1,0],[0,1],[1,1]])), [1,1,np.sqrt(2)], atol=1e-14)
    np.testing.assert_allclose(distances(np.array([[.99,0],[1.01,0]])), [.99,.99], atol=1e-14)


def map_points(points, models):
    return np.stack([points@matrix + offset for matrix,offset in models])


def compare_predicted(predictions, radii, observed=None):
    estimated = np.stack([distances(predictions[j]-predictions[i]) for i,j in EDGES])
    # Triangle bound for shortest distance on the torus. The inputs called
    # P90 are stress radii, not simultaneous statistical guarantees.
    lower = np.maximum(0, estimated - np.asarray([radii[i]+radii[j] for i,j in EDGES])[:,None])
    measured = None if observed is None else np.stack([distances(observed[j]-observed[i]) for i,j in EDGES])
    rows = []
    for k,(i,j) in enumerate(EDGES):
        prediction = estimated[k] >= MIN_SEPARATION
        row = {'pair': [i+1,j+1], 'points': int(prediction.size), 'predictedSeparated':int(prediction.sum()),
            'underCombinedP90Radius':int((lower[k]>=MIN_SEPARATION).sum()),
            'predictedDistanceQ10Q50Q90':np.quantile(estimated[k],[.1,.5,.9]).tolist()}
        if measured is not None:
            trial = measured[k] >= MIN_SEPARATION
            row.update(measuredSeparated=int(trial.sum()), empiricalDisagreements=int((prediction!=trial).sum()),
                       measuredDistanceQ10Q50Q90=np.quantile(measured[k],[.1,.5,.9]).tolist())
        rows.append(row)
    return {'pairs':rows, 'allThreePairsPredictedSeparated':int(np.all(estimated>=MIN_SEPARATION,axis=0).sum()),
        'allThreePairsUnderCombinedP90Radius':int(np.all(lower>=MIN_SEPARATION,axis=0).sum()),
        'allThreePairsMeasuredSeparated':None if measured is None else int(np.all(measured>=MIN_SEPARATION,axis=0).sum())}


def main():
    check_geometry()
    leaf, _ = exact('BKL046-M51-registrazione-comune-20261203/verifica.py',
                     '5ac6924656d1476deb3ecdbd0450dd907bf31f2aa420aae121f180cd195d8436')
    fit = runpy.run_path(str(leaf))['fit_transform']
    identity = np.eye(2),np.zeros(2)
    _, raw = exact('BKL046-Leo-Gaia-20261203/riscontro.json',
                   '91015d01fe823bce12ecbbbf678248abec44eef0394e547625197e8a6f3db195')
    leo = json.loads(raw)
    stars = [row['gaiaCentroidsNativeXY'] for row in leo['frames']]
    tests = sorted(set.intersection(*(set(frame['test']) for frame in stars)))
    if set(tests) != set(map(str,leo['heldOutIdsCommonToThreeFrames'])) or len(tests) < 40:
        raise ValueError('Common held-out Gaia sample differs')
    measured = np.asarray([[frame['test'][star] for star in tests] for frame in stars])
    models, radii = [identity],[0.]
    for frame, report in zip(stars[1:],leo['relativeToFirst'],strict=True):
        train = sorted(set(stars[0]['train']) & set(frame['train']))
        holdout = sorted(set(stars[0]['test']) & set(frame['test']))
        if len(train) != report['training'] or len(holdout) != report['heldout'] or set(train) & set(holdout):
            raise ValueError('Astrometric partition differs')
        model = fit(np,np.asarray([stars[0]['train'][s] for s in train]),
                    np.asarray([frame['train'][s] for s in train]),'similarity')
        residual = np.asarray([stars[0]['test'][s] for s in holdout]) @ model[0] + model[1] - np.asarray([frame['test'][s] for s in holdout])
        p90 = float(np.quantile(np.linalg.norm(residual,axis=1),.9))
        if not np.isclose(p90,report['heldoutP90NativePx']['similarity'],rtol=0,atol=1e-8):
            raise ValueError('Astrometric held-out residual differs')
        models.append(model)
        radii.append(p90)
    results = {'leoHeldOut': compare_predicted(map_points(measured[0],models),radii,measured)}
    _, raw = exact('BKL046-M51-RAW-Adiacenti-20261209/covarianza.json',
                   '70f60ef49e3601b2ac01be545ebb0706dcf673841d2299b2ff0ea1793ad31375')
    m51 = json.loads(raw)['registration']['relativeToFirst']
    models = [identity]+[(np.asarray(row['matrix']),np.asarray(row['shiftNativeXY'])) for row in m51]
    m51_radii = [0.]+[row['heldOutP90NativePx'] for row in m51]
    gx,gy = np.meshgrid(np.linspace(.1*5496,.9*5496,21),np.linspace(.1*3670,.9*3670,15))
    grid = np.column_stack((gx.ravel(),gy.ravel()))
    results['m51AdjacentCentralGrid'] = compare_predicted(map_points(grid,models),m51_radii)
    print(json.dumps({'protocol':'BKL046_MEASURED_CFA_DITHER_PHASE_SENSITIVITY_V1', 'results':results,
        'minimumDistanceNativePx':MIN_SEPARATION,'samePhasePeriodNativePx':2,'leoEmpiricalP90Radii':radii,
        'm51EmpiricalP90Radii':m51_radii,'simultaneousConfidenceClaim':False,'nativeExecutions':0,
        'scientificClosure':False},sort_keys=True,allow_nan=False))


if __name__ == '__main__':
    main()
