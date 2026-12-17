"""Re-evaluate N11B visit contrasts after the diffuse pixel-area correction."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np


DISK = Path('O:/')
PAM = DISK/'BKL046-N11B-FLC-PAM-diffuso-stelle-20261203'
BANDS = ('f658n','f660n')


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'Input differs: {path.name}')
    return json.loads(data)


def estimate(kind,x,y,xy,star):
    if kind == 'scale':
        return float(x@y/(x@x)), np.zeros(3)
    if kind == 'affine':
        coefficient, offset = np.linalg.lstsq(np.column_stack((x,np.ones_like(x))),y,rcond=None)[0]
        return float(coefficient), np.asarray([offset,0.,0.])
    if kind == 'additive':
        return 1.,np.asarray([np.mean(y-x),0.,0.])
    if kind in ('stellarGainConstant','stellarGainPlane'):
        scale = star['constant' if kind == 'stellarGainConstant' else 'plane']
        offset = np.asarray([np.mean(y-scale*x),0.,0.])
        if kind == 'stellarGainPlane':
            offset, _, rank, _ = np.linalg.lstsq(xy,y-scale*x,rcond=None)
            if rank != 3:
                raise ValueError('Spatial fit has insufficient rank')
        return scale,offset
    raise ValueError(f'Unexpected model: {kind}')


def main():
    corrected = pinned(PAM/'riscontro-diffuso.json',
        '0a1812666ca376f36be1fe105951ee7451357cdc6df27ec91a100b6c39214254')
    stars = pinned(PAM/'riscontro-stelle.json',
        '8b5f9149978f642fc0d2763937b6e226c7063e499d0a4880ffd5d2c318124dfe')
    earlier = pinned(DISK/'BKL046-N11B-F660N-scala-spaziale-20261203/riscontro.json',
        '06acd30bf6c3add43db77f0099a5a98b7a8821a8fd18eb527792cdad06cde5cf')
    grid = [row for row in corrected['grid'] if not row['isMainScienceCenter']]
    center, = [row for row in corrected['grid'] if row['isMainScienceCenter']]
    old_grid = {tuple(row['offsetEastNorthArcsec']):row['data']['byVisit']
                for row in earlier['rows'] if row['data'] and not row['isMainScienceCenter']}
    if len(grid) != 87 or len(old_grid) != 87 or set(old_grid) != {tuple(row['coordinates']) for row in grid}:
        raise ValueError('Old and corrected grid do not match')
    X = np.asarray([row['coordinates'] for row in grid])
    quadrant = 2*(X[:,0]>=0) + (X[:,1]>=0)
    design = np.column_stack((np.ones(len(X)),X/6))
    center_design = np.r_[1.,np.asarray(center['coordinates'])/6]
    output = {}
    for band in BANDS:
        accepted = [row for row in stars['pairs'] if row['filter'] == band and row['acceptedByVisit'] == {'01':2,'02':2}]
        unique, = accepted
        star = {mode:unique['modes'][mode]['detectorRatio'] for mode in ('constant','plane')}
        before = np.asarray([[old_grid[tuple(row['coordinates'])][band][visit] for visit in ('01','02')] for row in grid])
        after = np.asarray([[row['correctedMean'][band][visit] for visit in ('01','02')] for row in grid])
        np.testing.assert_allclose(before[:,1]/before[:,0], [row['oldRatios'][band] for row in grid],rtol=1e-12)
        np.testing.assert_allclose(after[:,1]/after[:,0], [row['correctedRatios'][band] for row in grid],rtol=1e-12)
        results = {}
        for label,samples in [('oldAreaTreatment',before),('correctedNominalArea',after)]:
            normal = float(np.median(samples[:,0]))
            x,y = (samples/normal).T
            models = ('scale','additive','affine') if label == 'oldAreaTreatment' else (
                'scale','additive','affine','stellarGainConstant','stellarGainPlane')
            results[label] = {}
            for model in models:
                folds = []
                for q in range(4):
                    train = quadrant != q
                    if min(train.sum(),(~train).sum()) < 8:
                        raise ValueError('Too few apertures in a fold')
                    gain,coeff = estimate(model,x[train],y[train],design[train],star)
                    residual = y[~train] - (gain*x[~train] + design[~train]@coeff)
                    folds.append({'quadrant':q,'gain':gain,'offsetCoefficients':coeff.tolist(),
                        'apertures':int((~train).sum()),'rms':float(np.sqrt(np.mean(residual**2)))})
                record = {'quadrants':folds,'meanHeldOutRms':float(np.mean([row['rms'] for row in folds]))}
                if label == 'correctedNominalArea':
                    gain,coeff = estimate(model,x,y,design,star)
                    at = center['correctedMean'][band]
                    record['centerResidual'] = float(at['02']/normal - (gain*at['01']/normal+center_design@coeff))
                else:
                    historic = [row['heldOutRmsInVisit01MedianUnits'] for row in earlier['heldOutModels']
                                if row['filter'] == band and row['model'] == model]
                    np.testing.assert_allclose([row['rms'] for row in folds],historic,rtol=1e-11,atol=1e-14)
                results[label][model] = record
        output[band] = {'stellarGainSensitivities':star,'sourceId':unique['sourceId'],'results':results}
    print(json.dumps({'protocol':'BKL046_N11B_AREA_CORRECTED_BACKGROUND_QUADRANTS_V1','bands':output,
        'gridApertures':87,'sameArchivedVisits':True,'originalFitsReproduced':True,
        'oneStellarGainReferencePerBand':True,'physicalBackgroundOriginDetermined':False,
        'absoluteFluxQualified':False,'nativeExecutions':0,'scientificClosure':False},
        sort_keys=True,allow_nan=False))


if __name__ == '__main__':
    main()
