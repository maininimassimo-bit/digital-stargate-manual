"""Compare M51 aperture correlation at equal sensor and sky coordinates."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import runpy

import numpy as np


WORKSPACE = Path(__file__).resolve().parents[1]
ADJACENT = WORKSPACE / 'BKL046-M51-RAW-Adiacenti-20261209'
RAW_H = Path(r'U:\coordinatore-r4-bkl046\BKL046-M51-RAW-Adiacenti-20261209-originali')
RAW_K = Path(r'O:\BKL046-CFA-Whirlpool-EOS6D-v1\originali')
VC = Path(r'C:\Program Files\DSG-MARS-PJSR-1719-Control\runtime\node')
NIGHT = Path(r'O:\BKL046-EOS6D-Notti-Archivio-20261207\notti.json')
SHAPE = 3670, 5496
DRAWS = 2048
LABELS = 'sensor', 'sky', 'westControl', 'eastControl'


def exact(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'Input differs: {path.name}')
    return data


def parsed(path, digest):
    return json.loads(exact(path, digest))


def load_program(folder, digest):
    leaf = WORKSPACE / folder / 'verifica.py'
    exact(leaf, digest)
    return runpy.run_path(str(leaf))


def prepare():
    adjacent = parsed(ADJACENT / 'riscontro.json',
        'f7f6163f22360619a5fd4ae67bf7c887979b40eee517607a4d24d9c8485c6807')
    calibrated = parsed(ADJACENT / 'covarianza.json',
        '70f60ef49e3601b2ac01be545ebb0706dcf673841d2299b2ff0ea1793ad31375')
    original = parsed(RAW_K / 'acquisizione.json',
        '95e4253dd93eca3ab2b8565bd12fe598967cd0e7fa290011bca8438db73fde36')
    footprint = parsed(WORKSPACE / 'BKL046-M51-copertura-intero-campo-20261203/riscontro.json',
        '445d2a6d52a25dd930c8513f359b87f2c5fb6b4f15ac004ba2d26fe591713612')
    times = parsed(NIGHT,'888a7526fd63e56245c65edcc85f1a666e5049d2ef88868c4c8ed16c67f317c0')
    times = {item['member']:item['dateTimeOriginal'] for item in times['fields']['M51']['observations']}
    if len({item['sha256'] for obj in (adjacent,original) for item in obj['samples']}) != 6:
        raise ValueError('The two RAW cohorts overlap')
    if not calibrated['sameNightAsSparseTriplet'] or not calibrated['sameFieldAsSparseTriplet']:
        raise ValueError('Unexpected adjacent cohort')
    loader = load_program('BKL046-Leo-Replica-Covarianza-Pose-Riscontro-20261209',
        '1219d7be382bc92190da98d9a02b9e9aa0a43f492e4d43b14ddf339f90cb34c8')['load_images']
    noise = load_program('BKL046-M51-covarianza-fondo-RAW-20261203',
        '1297edd6c01b25a049c4c515061fb38ee766475e9a71160aabcbc920a31b7be0')['noise']
    identity = np.eye(2), np.zeros(2)
    transforms = [identity] + [(np.asarray(row['matrix']), np.asarray(row['shiftNativeXY']))
                                for row in calibrated['registration']['relativeToFirst']]
    sparse = [(np.asarray(matrix),np.asarray(shift))
              for matrix,shift in footprint['results']['similarity']['frameMatricesAndOffsets']]
    return noise, [
        ('adjacent', loader(RAW_H, adjacent['samples'], VC, SHAPE), transforms, adjacent['samples'], times),
        ('sparse', loader(RAW_K, original['samples'], VC, SHAPE), sparse, original['samples'], times),
    ]


def sample(plane, center, parity, offsets, weights, noise):
    if (center.min() < 26 or center[0] >= SHAPE[1]-26 or center[1] >= SHAPE[0]-26):
        return None
    status, sigma = noise(np,plane,center,parity)
    if status != 'USED':
        return None
    x,y = (center-parity)//2
    flux = np.dot(weights,plane[y+offsets[:,1],x+offsets[:,0]])
    return flux/(sigma * np.linalg.norm(weights))


def correlations(sample):
    return np.corrcoef(sample, rowvar=False)[0,1:]


def bootstrap(data, indices, block_side, seed):
    cells = indices // block_side
    _, groups = np.unique(cells, axis=0, return_inverse=True)
    by_group = [np.flatnonzero(groups==index) for index in range(groups.max()+1)]
    random = np.random.default_rng(seed)
    deltas = []
    for _ in range(DRAWS):
        selected = np.concatenate([by_group[i] for i in random.integers(len(by_group),size=len(by_group))])
        sensor,sky,west,east = correlations(data[selected])
        deltas.append([sky-sensor, sky-(west+east)/2])
    if not np.all(np.isfinite(deltas)):
        raise ValueError('Degenerate spatial blocks')
    return {'blocks':len(by_group), 'quantile025_50_975':np.quantile(deltas,[.025,.5,.975],axis=0).T.tolist()}


def cohort(name, images, transforms, samples, times, noise):
    grid_y = 2*np.rint(np.linspace(.1*SHAPE[0],.9*SHAPE[0],15)/2).astype(int)
    grid_x = 2*np.rint(np.linspace(.1*SHAPE[1],.9*SHAPE[1],21)/2).astype(int)
    indices = np.array([(column,row) for row in range(len(grid_y)) for column in range(len(grid_x))])
    centers = np.column_stack((grid_x[indices[:,0]],grid_y[indices[:,1]]))
    yy,xx = np.indices((15,15))-7
    radius = 2*np.hypot(xx,yy)
    core,ring = radius<=6,(radius>=9)&(radius<=13)
    use = core|ring
    offsets = np.column_stack((xx[use],yy[use]))
    weights = np.where(core[use],1.,-core.sum()/ring.sum())
    if not np.isclose(weights.sum(),0.,rtol=0,atol=1e-14):
        raise ValueError('Aperture does not subtract a constant')
    controls = np.asarray([[-32,0],[32,0]])
    result = []
    for frame,(matrix,shift) in enumerate(transforms[1:],1):
        gap = (datetime.strptime(times[samples[frame]['member']],'%Y:%m:%d %H:%M:%S') -
               datetime.strptime(times[samples[0]['member']],'%Y:%m:%d %H:%M:%S')).total_seconds()
        pair = {'referenceFrame':samples[0]['member'], 'targetFrame':samples[frame]['member'],
                'gapSeconds':gap, 'channels':{}}
        for channel,parity in (('red',0),('blue',1)):
            ref,target = [np.ascontiguousarray(image[parity::2,parity::2]) for image in (images[0],images[frame])]
            values, kept, displacements = [], [], []
            for grid,base in zip(indices,centers,strict=True):
                same = base+parity
                sky = 2*np.rint((same@matrix+shift-parity)/2).astype(int)+parity
                targets = [same,sky,sky+controls[0],sky+controls[1]]
                observation = [sample(ref,same,parity,offsets,weights,noise)]
                observation += [sample(target,coordinate,parity,offsets,weights,noise) for coordinate in targets]
                if all(value is not None for value in observation):
                    kept.append(grid)
                    values.append(observation)
                    displacements.append(float(np.linalg.norm(sky-same)))
            if len(values)<150:
                raise ValueError(f'Insufficient common blank apertures: {len(values)}')
            values,kept = np.asarray(values),np.asarray(kept)
            correlation = correlations(values)
            pair['channels'][channel] = {'commonProbes':len(values),
                'medianSkyToSensorDisplacementNativePx':float(np.median(displacements)),
                'correlations':dict(zip(LABELS,correlation.tolist(),strict=True)),
                'skyMinusSensor':float(correlation[1]-correlation[0]),
                'skyMinusControlAverage':float(correlation[1]-correlation[2:].mean()),
                'pairedBootstrapColumns':['skyMinusSensor','skyMinusControlAverage'],
                'spatialBlockBootstrap':{str(side):bootstrap(values,kept,side,
                    430431+1000*(name=='sparse')+100*frame+10*parity+side) for side in (2,3)}}
        result.append(pair)
    return result


def main():
    noise,datasets = prepare()
    print(json.dumps({'protocol':'BKL046_M51_SKY_SENSOR_APERTURE_COVARIANCE_V1',
        'cohorts':{dataset[0]:cohort(*dataset,noise) for dataset in datasets}, 'nativeApertureRadius':6,
        'backgroundAnnulusNativeRadius':[9,13], 'controlDisplacementNativePx':32,
        'integerCfaSampling':True, 'nightCount':1, 'rawFrameCount':6, 'nativeExecutions':0,
        'scalarInstrumentAttribution':False,'scientificClosure':False},sort_keys=True,allow_nan=False))


if __name__ == '__main__':
    main()
