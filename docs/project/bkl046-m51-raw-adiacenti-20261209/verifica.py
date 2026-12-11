"""Compare spatially trained and sparse-triplet covariance on adjacent M51 lights."""
from hashlib import sha256
import json
from pathlib import Path
import runpy

import numpy as np


HERE = Path(__file__).resolve().parent
RAW = Path(r'U:\coordinatore-r4-bkl046\BKL046-M51-RAW-Adiacenti-20261209-originali')
VC = Path(r'C:\Program Files\DSG-MARS-PJSR-1719-Control\runtime\node')
PINS = {
    'loader': ('BKL046-Leo-Replica-Covarianza-Pose-Riscontro-20261209', '1219d7be382bc92190da98d9a02b9e9aa0a43f492e4d43b14ddf339f90cb34c8'),
    'aperture': ('BKL046-M51-covarianza-apertura-20261203', 'b15a274f7aa64faf750ebb7009595094d2b57518c663b2b659673269f7039761'),
    'raw': ('BKL046-M51-covarianza-fondo-RAW-20261203', '1297edd6c01b25a049c4c515061fb38ee766475e9a71160aabcbc920a31b7be0'),
    'scoring': ('BKL046-M51-Rumore-Covarianza-Quadranti-20261209', '6d291cf7404d9543d9c1d0f9b30c695bc5bcfcf7d7ce951e4e134397bb7547b5'),
    'transfer': ('BKL046-M51-Rumore-Dipendenza-Pose-20261209', 'd29d9c0499c22ee159e70d3ee0d5e107679a99de8dca02814c0a4b2a49ac90d2'),
    'registration': ('BKL046-M51-registrazione-comune-20261203', '5ac6924656d1476deb3ecdbd0450dd907bf31f2aa420aae121f180cd195d8436'),
}


def exact(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'Input differs: {path.name}')
    return data


def registration(images, samples, fit_transform):
    """Reuse the frozen Gaia match and its disjoint train/check sets."""
    from io import BytesIO
    import sys
    from tempfile import TemporaryDirectory
    from zipfile import ZipFile
    import rawpy

    original = HERE.parent / 'BKL046-M51-fotometria-RAW-20261203/packages'
    packages = HERE.parent / 'BKL046-riscontro-storage-20261202/runtime-decam-v476'
    base = Path(r'U:\coordinatore-r4-bkl046')
    sources = (
        ('DSG-Shared-BKL046-M51-Gaia-4114447151b3/BKL046-M51-Gaia-riferimento-v1.zip',
         '4114447151b3da80c0b64b189a1a08cfb3a5d1525d6512e884a97a0e4939a51d',
         ('misura.py', 'protocollo.json', 'gavo.vot')),
        ('DSG-Shared-BKL046-M51-associazioni-052aa154fdd1/BKL046-M51-associazioni-stellari-v1.zip',
         '052aa154fdd1a3366b71392b5cddf120deff43c3221df2a38f5bed91968899b0',
         ('misura.py', 'protocollo.json')),
    )
    with TemporaryDirectory(prefix='m51-adjacent-astrometry-') as name:
        folders = []
        for index, (leaf, digest, files) in enumerate(sources):
            folder = Path(name) / str(index)
            folder.mkdir()
            with ZipFile(BytesIO(exact(base / leaf, digest))) as archive:
                for file in files:
                    (folder / file).write_bytes(archive.read(file))
            folders.append(folder)
        study, matcher = folders
        code, delimiter, _ = (study / 'misura.py').read_text(encoding='utf-8-sig').partition('originals=args.capture')
        if not delimiter:
            raise ValueError('Frozen Gaia program boundary differs')
        saved = sys.argv
        namespace = {'__name__': 'pinned_gaia_astrometry'}
        try:
            sys.argv = ['misura.py', *map(str, (study, RAW, matcher, original, packages, VC, Path(name) / 'unused.json'))]
            exec(compile(code, str(study / 'misura.py'), 'exec'), namespace)
        finally:
            sys.argv = saved

        contexts, plates = [], []
        for matrix, sample in zip(images, samples, strict=True):
            with rawpy.imread(BytesIO(exact(RAW / sample['file'], sample['sha256']))) as decoded:
                stars = namespace['stars'](matrix, decoded.white_level)
            plate, context = namespace['fit_plate'](stars)
            if plate['status'] != 'MATCHED_GAIA_IDENTITIES':
                raise ValueError(f'Adjacent RAW Gaia match failed: {plate}')
            contexts.append(context)
            plates.append({'frame': sample['file'], 'train': plate['training'], 'holdout': plate['heldout'],
                           'plateHeldOutP90NativePx': plate['heldoutP90NativePx']})
        transforms, comparisons = [(np.eye(2), np.zeros(2))], []
        first, *others = contexts
        center = namespace['center']
        for context in others:
            def positions(side, role, identities):
                return 2 * (np.asarray([side[role][key] for key in identities]) + center) + .5

            train = sorted(first['train'].keys() & context['train'].keys())
            check = sorted(first['test'].keys() & context['test'].keys())
            if len(train) < 20 or len(check) < 20 or set(train) & set(check):
                raise ValueError('Sparse or intersecting Gaia partitions')
            matrix, offset = fit_transform(np, positions(first, 'train', train),
                                          positions(context, 'train', train), 'similarity')
            residual = positions(first, 'test', check) @ matrix + offset - positions(context, 'test', check)
            p90 = float(np.quantile(np.linalg.norm(residual, axis=1), .9))
            if p90 >= 1.0:
                raise ValueError(f'Gaia similarity did not meet held-out native pixel limit: {p90}')
            transforms.append((matrix,offset))
            comparisons.append({'trainingStars': len(train), 'heldOutStars': len(check),
                                'shiftNativeXY': offset.tolist(), 'matrix': matrix.tolist(),
                                'heldOutP90NativePx': p90})
    return transforms, {'gaiaPlates': plates, 'relativeToFirst': comparisons}


def main():
    report = json.loads(exact(HERE / 'riscontro.json',
        'f7f6163f22360619a5fd4ae67bf7c887979b40eee517607a4d24d9c8485c6807'))
    modules = {}
    for key, (folder, pin) in PINS.items():
        leaf = HERE.parent / folder / 'verifica.py'
        exact(leaf, pin)
        modules[key] = runpy.run_path(str(leaf))
    historical = json.loads(exact(HERE.parent / PINS['transfer'][0] / 'riscontro.json',
        '2d64629d739b95cf080e52c439f020bc514e21565a6ad27822e51f8421cb0eae'))
    shape = 3670, 5496
    images = modules['loader']['load_images'](RAW, report['samples'], VC, shape)
    transforms, geometry = registration(images, report['samples'], modules['registration']['fit_transform'])
    h, w = shape
    x = np.rint(np.linspace(.1*w, .9*w, 21)).astype(int)
    y = np.rint(np.linspace(.1*h, .9*h, 15)).astype(int)
    centers = np.array([(column, row) for row in y for column in x])
    yy, xx = np.indices((27,27))-13
    radius = np.hypot(xx, yy)
    core, ring = radius <= 6, (radius >= 9) & (radius <= 13)
    use = core | ring
    offsets = np.column_stack((xx[use], yy[use]))
    aperture = np.where(core[use], 1., -core.sum()/ring.sum())
    summary = {}
    transfer, scoring = modules['transfer'], modules['scoring']
    for index, (channel, parity) in enumerate((('red',0),('blue',1))):
        probes = modules['raw']['evaluate'](np, modules['aperture'], images, transforms, centers, offsets, aperture, parity)
        coordinates, data = (np.array(seq) for seq in zip(*probes['probeCentersAndFrameFluxVariances'], strict=True))
        flux = data[:,:,0]
        sigma = np.sqrt(data[:,:,1])
        normalized = flux/sigma
        quadrants = (coordinates[:,0] >= w/2).astype(int) + 2*(coordinates[:,1] >= h/2).astype(int)
        cases = []
        for quad in range(4):
            test = quadrants == quad
            if int(test.sum()) < 40:
                raise ValueError('Sparse held-out quadrant')
            local = np.corrcoef(normalized[~test], rowvar=False)
            a,b,c = historical['channels'][channel][quad]['trainCrossPoseCorrelation']
            imported = np.asarray([[1.,a,b],[a,1.,c],[b,c,1.]])
            models = {'independentExposures': np.eye(3), 'fromAdjacentOtherQuadrants': local,
                      'fromSparseSameNightTriplet': imported}
            measured = flux[test].mean(axis=1)
            scores = {name: measured/transfer['predicted'](matrix, sigma[test]) for name,matrix in models.items()}
            base = scores['independentExposures']
            cases.append({'quadrant': quad, 'holdout': int(test.sum()), 'trainAdjacentCorrelation': local[np.triu_indices(3,1)].tolist(),
                'metrics': {name:scoring['score'](values) for name,values in scores.items()},
                'bootstrap': {name:{str(step):transfer['interval'](coordinates[test], np.column_stack((base, scores[name])),
                    shape, step, 48429+100*index+10*quad+step, scoring['mad']) for step in (2,3)}
                    for name in ('fromAdjacentOtherQuadrants','fromSparseSameNightTriplet')}})
        summary[channel] = {'probes': len(data), 'exclusions': probes['statusCounts'], 'quadrants': cases}
    return {'protocol': 'BKL046_M51_ADJACENT_COVARIANCE_V1', 'rawExposures': 3, 'frameSpacingSeconds': 50,
            'sameNightAsSparseTriplet': True, 'sameFieldAsSparseTriplet': True, 'registration': geometry,
            'channels': summary, 'nativeExecutions': 0, 'scientificClosure': False}


if __name__ == '__main__':
    print(json.dumps(main(), sort_keys=True, allow_nan=False))
