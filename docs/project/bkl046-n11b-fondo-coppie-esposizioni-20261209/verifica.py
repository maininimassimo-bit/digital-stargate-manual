"""Transfer FLC background fits between independent exposures and sky quadrants."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np


DISK = Path('O:/')
BANDS = ('f658n','f660n')
DURATIONS = (348.,465.)
KINDS = ('scale','offset','planeOffset')


def pinned(leaf,digest):
    raw = leaf.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f'Unexpected file {leaf.name}')
    return json.loads(raw)


def fit(kind,x,y,design):
    if kind == 'scale':
        return float(x@y/(x@x)),np.zeros(3)
    if kind == 'offset':
        return 1.,np.asarray([np.mean(y-x),0.,0.])
    coeff,_,rank,_ = np.linalg.lstsq(design,y-x,rcond=None)
    if rank != 3:
        raise ValueError('Offset plane is rank deficient')
    return 1.,coeff


def main():
    source = pinned(DISK/'BKL046-N11B-F660N-scala-spaziale-20261203/riscontro.json',
                    '06acd30bf6c3add43db77f0099a5a98b7a8821a8fd18eb527792cdad06cde5cf')
    corrected = pinned(DISK/'BKL046-N11B-FLC-PAM-diffuso-stelle-20261203/riscontro-diffuso.json',
                      '0a1812666ca376f36be1fe105951ee7451357cdc6df27ec91a100b6c39214254')
    meta = source['exposures']
    if len(meta) != 8:
        raise ValueError('Unexpected exposure count')
    names = {(row['filter'],row['visit'],row['exposureSeconds']):key for key,row in meta.items()}
    if set(names) != {(band,v,t) for band in BANDS for v in ('01','02') for t in DURATIONS}:
        raise ValueError('Exposure pairs are not matched by duration')
    rows = [row for row in source['rows'] if row['data'] is not None and not row['isMainScienceCenter']]
    science, = [row for row in source['rows'] if row['data'] is not None and row['isMainScienceCenter']]
    checked = {tuple(row['coordinates']):row['correctedMean'] for row in corrected['grid']}
    X = np.asarray([row['offsetEastNorthArcsec'] for row in rows])
    if len(rows) != 87 or len(checked) != 88 or set(checked) != {tuple(row['offsetEastNorthArcsec']) for row in [*rows,science]}:
        raise ValueError('Unexpected paired aperture roster')
    quadrant = 2*(X[:,0]>=0) + (X[:,1]>=0)
    design = np.column_stack((np.ones(len(X)),X/6))
    center_design = np.r_[1.,np.asarray(science['offsetEastNorthArcsec'])/6]
    answer = {}
    for band in BANDS:
        def at(row,visit,t):
            name = names[band,visit,t]
            return (row['data']['perExposure'][name]*meta[name]['detectorAreaArcsec2']
                    / corrected['diffuseUsesNominalPixelArea'])

        measured = {t:np.asarray([[at(row,v,t) for v in ('01','02')] for row in rows]) for t in DURATIONS}
        expected = [[checked[tuple(row['offsetEastNorthArcsec'])][band][v] for v in ('01','02')] for row in rows]
        np.testing.assert_allclose((measured[348.]+measured[465.])/2,expected,rtol=1e-13,atol=0.)
        folds = []
        for train_time,test_time in (DURATIONS,DURATIONS[::-1]):
            norm = float(np.median(measured[train_time][:,0]))
            x,y = (measured[train_time]/norm).T
            u,v = (measured[test_time]/norm).T
            center_x,center_y = (at(science,s,test_time)/norm for s in ('01','02'))
            for kind in KINDS:
                gain,coeff = fit(kind,x,y,design)
                center_error = float(center_y - (gain*center_x+center_design@coeff))
                for q in range(4):
                    train = quadrant!=q
                    if min(train.sum(),(~train).sum()) < 8:
                        raise ValueError('Insufficient quadrant support')
                    gain,coeff = fit(kind,x[train],y[train],design[train])
                    error = v[~train] - (gain*u[~train]+design[~train]@coeff)
                    folds.append({'trainingExposureSeconds':train_time,'testExposureSeconds':test_time,
                        'testQuadrant':q,'model':kind,'apertures':int((~train).sum()),
                        'rms':float(np.sqrt(np.mean(error**2))), 'centerResidual':center_error})
        answer[band] = folds
    print(json.dumps({'protocol':'BKL046_N11B_EXPOSURE_PAIR_BACKGROUND_TRANSFER_V1','pairedBands':answer,
        'nominalAreaReplayVerified':True,'gridApertures':87,'separateExposurePairs':True,
        'sameVisitsAndCommonDqSupport':True,'centerExcludedFromTraining':True,
        'newIndependentVisits':0,'physicalBackgroundOriginDetermined':False,'nativeExecutions':0,
        'scientificClosure':False},sort_keys=True,allow_nan=False))


if __name__ == '__main__':
    main()
