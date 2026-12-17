"""Compare three joint noise budgets on the frozen M51 stellar holdout."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import numpy as np


PINS = {
    'BKL046-M51-rumore-stellare-20261203/verifica.py': 'ccd865bc76422fe32553f45e6a2815ce9d6a407bda3cb4333ae16b0488dc39dd',
    'BKL046-M51-rumore-stellare-20261203/riscontro.json': 'e961a366f60480cd670a2218122af71ba09c0bac6343701fb66f8e5fb6e3b5de',
    'BKL046-M51-Rumore-Stellare-Congiunto-20261209/verifica.py': '9d256ed9dc26352d97fe59bd49b02c512d72b0fef3651ed60670ec8c5a3e58b5',
}
BASIS = np.array([[-1., 1., 0.], [-1., 0., 1.]])
COMMON = BASIS @ BASIS.T
LIMIT_95 = -2 * np.log(.05)
GRID = np.r_[0., np.geomspace(.0001, .2, 601)]


def load(root):
    for leaf, expected in PINS.items():
        if sha256((root / leaf).read_bytes()).hexdigest() != expected:
            raise ValueError(f'Archived source differs: {leaf}')
    source = runpy.run_path(str(root / next(iter(PINS))))
    joint = runpy.run_path(str(root / 'BKL046-M51-Rumore-Stellare-Congiunto-20261209/verifica.py'))
    reference = json.loads((root / 'BKL046-M51-rumore-stellare-20261203/riscontro.json').read_bytes())
    return source, joint, reference['models'], source['load'](root)


def scores(values, location, covariance, distance):
    q = distance(values, location, covariance, 0.)
    sign, logdet = np.linalg.slogdet(covariance)
    if not np.all(sign > 0):
        raise ValueError('Nonpositive covariance')
    return q, q + logdet


def compare(values, covariance, nfit, flux, joint, draws):
    fit_location, distance = joint['fit_location'], joint['distance']
    train, test = values[:nfit], values[nfit:]
    train_v, test_v = covariance[:nfit], covariance[nfit:]
    center, offset_v = fit_location(train, np.linalg.inv(train_v))
    nominal_train_q = distance(train, center, train_v, 0.)
    factor = float(np.sqrt(nominal_train_q.sum() / (2 * (nfit - 1))))

    def profile(floor):
        augmented = train_v + floor**2 * COMMON
        loc, loc_v = fit_location(train, np.linalg.inv(augmented))
        _, loss = scores(train, loc, augmented, distance)
        return float(loss.sum()), loc, loc_v

    index = min(range(len(GRID)), key=lambda index: profile(GRID[index])[0])
    if index == len(GRID) - 1:
        raise ValueError('Additive grid is too narrow')
    floor = float(GRID[index])
    _, additive_center, additive_offset_v = profile(floor)
    predictions = {
        'nominal': (center, test_v + offset_v),
        'multiplicative': (center, factor**2 * (test_v + offset_v)),
        'additivePerExposure': (additive_center, test_v + floor**2 * COMMON + additive_offset_v),
    }
    faint = flux[nfit:] <= np.median(flux[:nfit])
    if faint.sum() < 5 or (~faint).sum() < 5:
        raise ValueError('Holdout brightness group too small')
    outputs = {}
    losses = {}
    for label, (location, prediction) in predictions.items():
        q, loss = scores(test, location, prediction, distance)
        losses[label] = loss
        outputs[label] = {
            'outsideJoint95': int(np.sum(q > LIMIT_95)), 'medianSquaredDistance': float(np.median(q)),
            'meanJointDeviance': float(np.mean(loss)),
            'outsideJoint95FaintThenBright': [int(np.sum(q[group] > LIMIT_95)) for group in (faint, ~faint)],
        }
    intervals = {}
    for left, right in [('additivePerExposure', 'nominal'), ('multiplicative', 'nominal'),
                        ('additivePerExposure', 'multiplicative')]:
        difference = losses[left] - losses[right]
        intervals[f'{left}Minus{right}'] = {'mean': float(difference.mean()),
            'pairedHoldoutBootstrap95': np.quantile(difference[draws].mean(axis=1), [.025, .975]).tolist()}
    return {'trainScale': factor, 'trainAdditiveMagPerExposure': floor, 'additiveGridIndex': index,
            'holdoutFaintThenBright': [int(faint.sum()), int((~faint).sum())],
            'heldOut': outputs, 'heldOutScoreDifferences': intervals}


def main(root):
    source, joint, gains, data = load(root)
    train, test = data['split']['fitIds'], data['split']['testIds']
    ids = train + test
    frames = data['direct']['frames']
    if len(train) != 29 or len(test) != 29 or len(set(ids)) != 58 or len(frames) != 3:
        raise ValueError('Frozen holdout differs')
    color = np.array([[frame['stars'][star]['blueMinusRedMag'] for star in ids] for frame in frames])
    values = (BASIS @ color).T
    measurements = np.array([[[[frame['stars'][star]['channels'][channel][field]
        for field in ('signalDN', 'sampleCount', 'backgroundOnlySNR')] for channel in ('red', 'blue')]
        for star in ids] for frame in frames])
    flux = np.exp(np.mean(np.log(measurements[..., 0]), axis=(0, 2)))
    draws = np.random.default_rng(515829).integers(len(test), size=(4096, len(test)))
    results = {}
    reversed_split = {}
    reversed_order = np.r_[len(train):len(ids), :len(train)]
    for label in ('p10Bound', 'central', 'p90Bound'):
        gain = np.asarray(gains[label]['gainElectronsPerDnRedThenBlue'])
        _, total = source['sigma_model'](np, measurements, gain, 40)
        covariance = np.einsum('ik,ks,jk->sij', BASIS, total, BASIS)
        results[label] = compare(values, covariance, len(train), flux, joint, draws)
        reversed_split[label] = compare(values[reversed_order], covariance[reversed_order], len(test),
                                        flux[reversed_order], joint, draws)
    return {'schema': 'BKL046_M51_STELLAR_NOISE_FLOOR_HOLDOUT_V1', 'models': results,
            'fitStars': len(train), 'heldOutStars': len(test), 'sharedExposureCovariance': True,
            'brightnessCutFromTrainingOnly': True, 'sameThreeExposures': True,
            'bootstrapConditionsOnFittedModels': True, 'reversedSplitSensitivityOnly': reversed_split,
            'nativeExecutions': 0, 'scientificClosure': False}


if __name__ == '__main__':
    print(json.dumps(main(Path(sys.argv[1])), sort_keys=True, allow_nan=False))
