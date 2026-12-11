"""Replay M51 RAW photometry and test fixed aperture-centre perturbations."""

from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np


DRIVER = 'c5b556069050659f027a4ee5e17d353a9deabf2b13d3f5497c444e2cdc2f6fc8'
REFERENCE = 'e912eb54b5e480d997e31d505dc701230f9d34728619f14f97f8411d291c6cfa'
SPLIT = '21b425374b071bb126738ceb2bf9401820431274e1660c59c1c3ce64c15aa9f1'
CPP_RUNTIME = '59d325227321d52b9a523ea401ce6787a5d59f78229a0ff3a6f124e5d3445685'
OFFSETS = [(axis, shift) for axis in (0, 1) for shift in (-.5, -.25, .25, .5)]


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f'Archived input differs: {path.name}')
    return raw


def replay(workspace, sources, packages, vc, ids):
    checked(vc / 'msvcp140.dll', CPP_RUNTIME)
    original = workspace / 'BKL046-M51-fotometria-RAW-20261203'
    driver = original / 'verifica.py'
    text = checked(driver, DRIVER).decode('utf-8-sig')
    expected = json.loads(checked(original / 'riscontro.json', REFERENCE))
    invocation = 'str(source_id): photometry(np, image, colors,'
    replacement = 'str(source_id): probe(sample["sha256"], str(source_id), photometry, np, image, colors,'
    if text.count(invocation) != 1:
        raise ValueError('Frozen measurement boundary differs')
    details = {}

    def probe(frame, source, photometry, lib, image, colors, center, peaks, limits):
        nominal = photometry(lib, image, colors, center, peaks, limits)
        if source in ids:
            variants = []
            for axis, shift in OFFSETS:
                moved = center.copy()
                moved[axis] += shift
                variants.append(photometry(lib, image, colors, moved, peaks, limits))
            details[(frame, source)] = (center.copy(), variants)
        return nominal

    scope = {'__name__': 'frozen_m51_photometry', 'probe': probe}
    exec(compile(text.replace(invocation, replacement), str(driver), 'exec'), scope)
    with TemporaryDirectory(prefix='bkl046-m51-aperture-replay-') as name:
        output = Path(name) / 'nominal.json'
        wheel = original / 'rawpy-0.25.1-cp312-cp312-win_amd64.whl'
        args = {'sources': sources, 'packages': packages, 'vc': vc, 'wheel': wheel, 'output': output}
        previous = sys.argv
        try:
            sys.argv = ['verifica.py', *[part for key, value in args.items() for part in ('--' + key, str(value))]]
            scope['main']()
        finally:
            sys.argv = previous
        if json.loads(output.read_bytes()) != expected:
            raise ValueError('Nominal photometry report does not replay')
    return expected['frames'], details


def compare_phase(positions, observed, nfit):
    phase = np.concatenate((np.sin(np.pi * positions), np.cos(np.pi * positions)), axis=-1)
    differences = phase[1:] - phase[0]
    colors = observed[1:] - observed[0]
    baseline = colors[:, :nfit].mean(axis=1)
    centered_predictors = differences - differences[:, :nfit].mean(axis=1)[:, None, :]
    train_matrix = centered_predictors[:, :nfit].reshape(-1, 4)
    train_residual = (colors[:, :nfit] - baseline[:, None]).reshape(-1)
    coefficients, _, rank, _ = np.linalg.lstsq(train_matrix, train_residual, rcond=None)
    if rank != 4:
        raise ValueError('Degenerate phase fit')
    residuals = colors[:, nfit:] - baseline[:, None]
    corrected = residuals - centered_predictors[:, nfit:] @ coefficients
    losses = (np.mean(corrected**2, axis=0) - np.mean(residuals**2, axis=0))
    draws = np.random.default_rng(515830).integers(len(losses), size=(4096, len(losses)))
    return {'heldOutRmsMagNominalThenPhase': [float(np.sqrt(np.mean(value**2))) for value in (residuals, corrected)],
            'pairedMeanSquaredDeltaMag2': float(losses.mean()),
            'pairedHoldoutBootstrap95Mag2': np.quantile(losses[draws].mean(axis=1), [.025, .975]).tolist(),
            'coefficientsMag': coefficients.tolist()}


def main(workspace, sources, packages, vc):
    split = json.loads(checked(workspace / 'BKL046-M51-colore-GaiaXP-20261203/riscontro.json', SPLIT))
    ids = split['fitIds'] + split['testIds']
    nfit = len(split['fitIds'])
    if nfit != 29 or len(ids) != 58 or len(set(ids)) != 58:
        raise ValueError('Frozen cohort differs')
    frames, details = replay(workspace, sources, packages, vc, set(ids))
    if len(frames) != 3 or len(details) != 174:
        raise ValueError('Not all frozen frame-star measurements replayed')
    positions = np.array([[details[(frame['rawSha256'], source)][0] for source in ids] for frame in frames])
    observed = np.array([[frame['stars'][source]['blueMinusRedMag'] for source in ids] for frame in frames])
    rows = []
    for index, (axis, shift) in enumerate(OFFSETS):
        cases = [[details[(frame['rawSha256'], source)][1][index] for source in ids[nfit:]] for frame in frames]
        statuses = sorted({row['status'] for case in cases for row in case})
        counters = {status: sum(row['status'] == status for case in cases for row in case) for status in statuses}
        robust = []
        for i, case in enumerate(cases):
            absolute = [abs(row['blueMinusRedMag'] - nominal) for row, nominal in zip(case, observed[i, nfit:])
                        if row['status'] == 'MEASURED']
            if not absolute:
                raise ValueError('No valid perturbations in frame')
            robust.append(float(np.quantile(absolute, .9)))
        rows.append({'axis': 'xy'[axis], 'shiftNativePixels': shift, 'statuses': counters, 'p90ByFrameMag': robust})
    return {'schema': 'BKL046_M51_CFA_SUBPIXEL_REPLAY_V1', 'nominalReportReplayed': True, 'heldOutStars': 29,
            'cases': rows, 'heldOutPhaseModel': compare_phase(positions, observed, nfit),
            'phaseFitUsesTrainingOnly': True, 'sameThreeExposures': True, 'nativeExecutions': 0, 'scientificClosure': False}


if __name__ == '__main__':
    print(json.dumps(main(*map(Path, sys.argv[1:])), sort_keys=True, allow_nan=False))
