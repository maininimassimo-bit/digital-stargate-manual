"""Compare repeatable blank-aperture residuals across disjoint fields."""
from hashlib import sha256
import json
from pathlib import Path
import runpy

import numpy as np


WORKSPACE = Path(__file__).resolve().parents[1]
REFERENCE = WORKSPACE / 'BKL046-M51-Cielo-Sensore-Covarianza-20261209/verifica.py'
LEO = Path(r'O:\BKL046-Leo-RAW-indipendente-20261203\originali')
OFFSETS = np.asarray([[0, 0], [-32, 0], [32, 0], [0, -32], [0, 32]])
LABELS = ('same', 'xMinus', 'xPlus', 'yMinus', 'yPlus')


def correlations(values):
    return np.corrcoef(values, rowvar=False)[0, 1:]


def intervals(values, cells, side, seed):
    _, groups = np.unique(cells // side, axis=0, return_inverse=True)
    blocks = [np.flatnonzero(groups == i) for i in range(groups.max() + 1)]
    rng = np.random.default_rng(seed)
    deltas = []
    for selection in rng.integers(len(blocks), size=(2048, len(blocks))):
        coeff = correlations(values[np.concatenate([blocks[i] for i in selection])])
        deltas.append(coeff[0] - np.mean(coeff[1:]))
    if not np.all(np.isfinite(deltas)):
        raise ValueError('Degenerate spatial bootstrap')
    return {'blocks': len(blocks), 'interval': np.quantile(deltas, [.025, .5, .975]).tolist()}


def compare(m51, leo, parity, shape, sample, noise, seed):
    gx = 2*np.rint(np.linspace(.1*shape[1], .9*shape[1], 21)/2).astype(int) + parity
    gy = 2*np.rint(np.linspace(.1*shape[0], .9*shape[0], 15)/2).astype(int) + parity
    yy, xx = np.indices((15, 15))-7
    radius = 2*np.hypot(xx, yy)
    core, ring = radius <= 6, (radius >= 9) & (radius <= 13)
    use = core | ring
    offsets = np.column_stack((xx[use], yy[use]))
    weights = np.where(core[use], 1., -core.sum()/ring.sum())
    m51 = [np.ascontiguousarray(image[parity::2, parity::2]) for image in m51]
    leo = [np.ascontiguousarray(image[parity::2, parity::2]) for image in leo]
    values, cells = [], []
    for row, y in enumerate(gy):
        for col, x in enumerate(gx):
            center = np.array([x, y])
            ref = [sample(frame, center, parity, offsets, weights, noise) for frame in m51]
            targets = [[sample(frame, center + displacement, parity, offsets, weights, noise)
                        for frame in leo] for displacement in OFFSETS]
            if any(value is None for group in [ref, *targets] for value in group):
                continue
            values.append([float(np.mean(group)) for group in [ref, *targets]])
            cells.append([col, row])
    if len(values) < 150:
        raise ValueError('Too few common blank apertures')
    values, cells = np.asarray(values), np.asarray(cells)
    coeff = correlations(values)
    return {'commonPositions': len(values), 'correlations': dict(zip(LABELS, coeff.tolist(), strict=True)),
            'sameMinusMeanOffset': float(coeff[0] - coeff[1:].mean()),
            'blocks': {str(side): intervals(values, cells, side, seed + side) for side in (2, 3)}}


def main():
    if sha256(REFERENCE.read_bytes()).hexdigest() != 'dd6d50657fe0907559fe429a65b5947ff6a85c24fff517c15763a77c6989e31f':
        raise ValueError('Bayer aperture reference differs')
    prior = runpy.run_path(str(REFERENCE))
    noise, cohorts = prior['prepare']()
    parsed = prior['parsed']
    leo = parsed(LEO / 'acquisizione.json', '692c16c9ef34b6b114e0b1f2bb763ec276d76758e0d03da674e4bace48f3292e')
    times = parsed(prior['NIGHT'], '888a7526fd63e56245c65edcc85f1a666e5049d2ef88868c4c8ed16c67f317c0')
    leo_times = {row['member']: row['dateTimeOriginal'] for row in times['fields']['Leo']['observations']}
    m51_dates = [lookup[row['member']][:10] for _, _, _, samples, lookup in cohorts for row in samples]
    leo_dates = [leo_times[row['member']][:10] for row in leo['samples']]
    inputs = [row['sha256'] for _, _, _, samples, _ in cohorts for row in samples]
    inputs.extend(row['sha256'] for row in leo['samples'])
    if len(cohorts) != 2 or len(set(inputs)) != 9 or len(set(m51_dates + leo_dates)) != 1:
        raise ValueError('Unexpected independent field inventory')
    loader = prior['load_program']('BKL046-Leo-Replica-Covarianza-Pose-Riscontro-20261209',
        '1219d7be382bc92190da98d9a02b9e9aa0a43f492e4d43b14ddf339f90cb34c8')['load_images']
    leo_frames = loader(LEO, leo['samples'], prior['VC'], prior['SHAPE'])
    cases = {}
    for i, (name, images, _, _, _) in enumerate(cohorts):
        cases[name] = {band: compare(images, leo_frames, parity, prior['SHAPE'], prior['sample'], noise,
                                    432000 + 100*i + 10*parity)
                       for band, parity in [('red', 0), ('blue', 1)]}
    print(json.dumps({'protocol': 'BKL046_DISJOINT_FIELD_FIXED_SENSOR_V1', 'cases': cases,
                      'nightCount': 1, 'rawFrameCount': 9, 'sameLeoTripletReused': True, 'rawSha256': inputs,
                      'offsetsNativeXY': OFFSETS.tolist(), 'integerCfaSampling': True, 'nativeExecutions': 0,
                      'instrumentAttribution': False, 'scientificClosure': False}, sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    main()
