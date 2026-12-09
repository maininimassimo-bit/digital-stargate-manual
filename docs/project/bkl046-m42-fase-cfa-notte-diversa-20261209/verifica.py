"""Stress-test the frozen M51 phase correction on the M42 Canon 40D series."""

from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f'Archived input differs: {path.name}')
    return raw


def replay(workspace, originals, vc):
    direct = workspace / 'BKL046-M51-fotometria-RAW-20261203'
    code = direct / 'verifica.py'
    checked(code, 'c5b556069050659f027a4ee5e17d353a9deabf2b13d3f5497c444e2cdc2f6fc8')
    photometry = runpy.run_path(str(code))['photometry']
    wheel = checked(direct / 'rawpy-0.25.1-cp312-cp312-win_amd64.whl',
                    'fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562')
    checked(vc / 'msvcp140.dll', '59d325227321d52b9a523ea401ce6787a5d59f78229a0ff3a6f124e5d3445685')
    manifest = json.loads(checked(originals / 'acquisizione.json', '64a6940383b2b337ac5f21b5c67cce9f67211304f1850f4e334cd8b8a7363568'))
    catalogue = json.loads(checked(originals / 'riscontro-gaia-dr3-avanzato.json', '98b46ea6fd386c24cb28933e5433b0f16989c167185407865b8804e45de052d3'))
    control = json.loads(checked(originals / 'dettaglio-fotometria-gaia.json', '00a1890bcb331af2510af5f1afff78e291ed6b77d7762c9400c09b2b80d6a676'))
    ids = control['sourceIds']
    train = np.asarray(control['trainingMask'], dtype=bool)
    frames = catalogue['results']
    if len(set(ids)) != 44 or train.sum() != 20 or len(frames) != 16:
        raise ValueError('Frozen green-photometry census differs')
    exposure = {row['name']: row for row in manifest['originals'] if '/lights/' in row['member']}
    dates = {row['originalLocalTime'].split(' ')[0] for row in exposure.values()}
    if len(exposure) != 16 or dates != {'2022:03:02'} or any(row['camera'] != 'Canon EOS 40D' for row in exposure.values()):
        raise ValueError('Unexpected independent night or camera')
    colors, positions, statuses = [], [], Counter()
    with TemporaryDirectory(prefix='bkl046-m42-phase-', ignore_cleanup_errors=True) as temp:
        with ZipFile(BytesIO(wheel)) as archive:
            archive.extractall(temp)
        sys.path.insert(0, temp)
        try:
            with os.add_dll_directory(str(Path(temp) / 'rawpy')), os.add_dll_directory(str(vc)):
                import rawpy

                if rawpy.libraw_version != (0, 21, 4):
                    raise ValueError('Unexpected RAW decoder')
                for frame in frames:
                    row = exposure[frame['name']]
                    raw = checked(originals / row['name'], row['sha256'])
                    all_points = {match['sourceId']: 2 * np.asarray(match['xyGreen']) + .5
                                  for match in frame['matches']}
                    neighbors = np.asarray(list(all_points.values()))
                    positions.append(np.asarray([all_points[source] for source in ids]))
                    measured = []
                    with rawpy.imread(BytesIO(raw)) as camera:
                        image, mosaic = camera.raw_image_visible, camera.raw_colors_visible
                        np.testing.assert_array_equal(mosaic[:2, :2], [[0, 1], [3, 2]])
                        if image.shape != (2602, 3908):
                            raise ValueError('M42 RAW geometry differs')
                        limits = camera.camera_white_level_per_channel or [camera.white_level] * 4
                        for source in ids:
                            result = photometry(np, image, mosaic, all_points[source], neighbors, limits)
                            statuses[result['status']] += 1
                            measured.append(result.get('blueMinusRedMag', np.nan))
                    colors.append(measured)
        finally:
            sys.path.remove(temp)
    return np.asarray(colors), np.asarray(positions), train, dict(sorted(statuses.items()))


def study(colors, positions, train, coefficients):
    keep = np.isfinite(colors).all(axis=0)
    colors, positions, train = colors[:, keep], positions[:, keep], train[keep]
    if min(train.sum(), (~train).sum()) < 12:
        raise ValueError('Too few eligible red/blue sources in the frozen split')
    phase = np.concatenate((np.sin(np.pi * positions), np.cos(np.pi * positions)), axis=-1)
    center_by_star = lambda value: value - value.mean(axis=0, keepdims=True)
    residuals = []
    for data in (colors, colors - phase @ coefficients):
        contrasts = center_by_star(data)
        zeros = contrasts[:, train].mean(axis=1, keepdims=True)
        residuals.append(contrasts[:, ~train] - zeros)
    losses = np.mean(residuals[1] ** 2 - residuals[0] ** 2, axis=0)
    draws = np.random.default_rng(515832).integers(len(losses), size=(4096, len(losses)))
    return {'trainForPoseOffsetsOnly': int(train.sum()), 'heldOutStars': int((~train).sum()),
            'holdoutRmsMagNominalThenM51Phase': [float(np.sqrt(np.mean(row**2))) for row in residuals],
            'pairedMeanSquaredDeltaMag2': float(losses.mean()),
            'pairedHoldoutBootstrap95Mag2': np.quantile(losses[draws].mean(axis=1), [.025, .975]).tolist(),
            'm51CoefficientsTransferredWithoutRefit': True}


def main(workspace, originals, vc):
    m51 = json.loads(checked(workspace / 'BKL046-M51-Parita-Sottopixel-20261209/riscontro.json',
                            'dfbaf6753a915f71ebbad1228c544cca43836870c3ed8898a21cbc4a7c3be708'))
    colors, positions, train, statuses = replay(workspace, originals, vc)
    coefficients = np.asarray(m51['heldOutPhaseModel']['coefficientsMag'])
    result = study(colors, positions, train, coefficients)
    blocks = [study(colors[block], positions[block], train, coefficients)
              for block in (slice(0, 8), slice(8, 16))]
    return {'schema': 'BKL046_M42_CFA_PHASE_DIFFERENT_CAMERA_NIGHT_V1', 'raws': 16,
            'nominalGreenCohort': 44, 'measurementStatuses': statuses, 'leoM51CaptureDate': '2022-03-11',
            'm42CaptureDate': '2022-03-02', 'm42Camera': 'Canon EOS 40D', 'm51Camera': 'Canon EOS 6D',
            'phaseTransfer': result, 'eightPoseBlockSensitivityOnly': blocks,
            'nativeExecutions': 0, 'scientificClosure': False}


if __name__ == '__main__':
    print(json.dumps(main(*map(Path, sys.argv[1:])), sort_keys=True, allow_nan=False))
