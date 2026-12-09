"""Transfer M51's CFA phase term to independent RAWs of the Leo Triplet."""

import ast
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


PINS = {
    'BKL046-Leo-trasferimento-cromatico-20261203/riscontro.json': 'a53aa444bc56b0ca8e843e9edf0642d38cf73c0d7f0e33bf2d453002d5340738',
    'BKL046-Leo-Gaia-20261203/riscontro.json': '91015d01fe823bce12ecbbbf678248abec44eef0394e547625197e8a6f3db195',
    'BKL046-M51-Parita-Sottopixel-20261209/riscontro.json': 'dfbaf6753a915f71ebbad1228c544cca43836870c3ed8898a21cbc4a7c3be708',
    'BKL046-M51-colore-GaiaXP-20261203/riscontro.json': '21b425374b071bb126738ceb2bf9401820431274e1660c59c1c3ce64c15aa9f1',
    'BKL046-M51-fotometria-RAW-20261203/verifica.py': 'c5b556069050659f027a4ee5e17d353a9deabf2b13d3f5497c444e2cdc2f6fc8',
}
OFFSETS = [(axis, shift) for axis in (0, 1) for shift in (-.5, -.25, .25, .5)]


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f'Archived input differs: {path.name}')
    return data


def require(ok, message):
    if not ok:
        raise ValueError(message)


def measure(root, sources, originals, vc, ids, astrometry, transfer):
    direct = 'BKL046-M51-fotometria-RAW-20261203/verifica.py'
    checked(root / direct, PINS[direct])
    photometry = runpy.run_path(str(root / direct))['photometry']
    matcher = sources / 'BKL046-M51-associazioni-stellari-v1'
    config = json.loads(checked(matcher / 'protocollo.json', '58b7f521ad2a77f7a1c63968fbc85dc2da44cc043a34d4f239920724c2cb1489'))
    node = ast.parse(checked(matcher / 'misura.py', '9017af68d1fedc5867bb841b3d5c9a55ea56d2adc275cdf90939727d4779b5af'))
    functions = [item for item in node.body if isinstance(item, ast.FunctionDef) and item.name == 'stars']
    require(len(functions) == 1, 'Expected one pinned peak selector')
    center = np.array(config['detectorShapeYX'][::-1]) / 4
    scope = {'np': np, 'plan': config, 'center': center, 'require': require}
    exec(compile(ast.Module(body=functions, type_ignores=[]), 'frozen_peak_selector', 'exec'), scope)
    receipt = json.loads(checked(originals / 'acquisizione.json', '692c16c9ef34b6b114e0b1f2bb763ec276d76758e0d03da674e4bace48f3292e'))
    m51 = json.loads(checked(root / 'BKL046-M51-fotometria-RAW-20261203/riscontro.json',
                            'e912eb54b5e480d997e31d505dc701230f9d34728619f14f97f8411d291c6cfa'))
    hashes = {sample['sha256'] for sample in receipt['samples']}
    require(len(hashes) == 3 and not hashes & {frame['rawSha256'] for frame in m51['frames']}, 'RAW frames overlap')
    wheel = checked(root / 'BKL046-M51-fotometria-RAW-20261203/rawpy-0.25.1-cp312-cp312-win_amd64.whl',
                    'fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562')
    checked(vc / 'msvcp140.dll', '59d325227321d52b9a523ea401ce6787a5d59f78229a0ff3a6f124e5d3445685')
    positions, colors, variants = [], [], []
    with TemporaryDirectory(prefix='bkl046-leo-subpixel-', ignore_cleanup_errors=True) as temp:
        with ZipFile(BytesIO(wheel)) as archive:
            archive.extractall(temp)
        sys.path.insert(0, temp)
        try:
            with os.add_dll_directory(str(Path(temp) / 'rawpy')), os.add_dll_directory(str(vc)):
                import rawpy

                require(rawpy.__version__ == '0.25.1' and rawpy.libraw_version == (0, 21, 4), 'Unexpected RAW decoder')
                for sample, astro, reference in zip(receipt['samples'], astrometry['frames'], transfer['reportFrames'], strict=True):
                    require(sample['sha256'] == astro['sha256'], 'Raw and plate identity differ')
                    data = checked(originals / sample['file'], sample['sha256'])
                    with rawpy.imread(BytesIO(data)) as camera:
                        image, mosaic = camera.raw_image_visible, camera.raw_colors_visible
                        np.testing.assert_array_equal(mosaic[:2, :2], [[0, 1], [3, 2]])
                        peaks = 2 * (scope['stars'](image, camera.white_level) + center) + .5
                        limits = camera.camera_white_level_per_channel
                        require(limits == [12507] * 4, 'Decoder limit differs')
                        frame_pos, frame_colors, frame_variants = [], [], []
                        for source in ids:
                            xy = np.array(astro['gaiaCentroidsNativeXY']['test'][source])
                            baseline = photometry(np, image, mosaic, xy, peaks, limits)
                            require(baseline == reference[source]['direct'] and baseline['status'] == 'MEASURED',
                                    'Nominal Leo photometry does not replay')
                            frame_pos.append(xy)
                            frame_colors.append(baseline['blueMinusRedMag'])
                            cases = []
                            for axis, shift in OFFSETS:
                                shifted = xy.copy()
                                shifted[axis] += shift
                                cases.append(photometry(np, image, mosaic, shifted, peaks, limits))
                            frame_variants.append(cases)
                        positions.append(frame_pos)
                        colors.append(frame_colors)
                        variants.append(frame_variants)
        finally:
            sys.path.remove(temp)
    return np.asarray(positions), np.asarray(colors), variants


def compare_transfer(positions, colors, coefficients, nfit):
    phase = np.concatenate((np.sin(np.pi * positions), np.cos(np.pi * positions)), axis=-1)
    phase_change = phase[1:] - phase[0]
    terms = phase_change @ coefficients
    differences = colors[1:] - colors[0]
    nominal_zero = differences[:, :nfit].mean(axis=1)
    corrected = differences - terms
    corrected_zero = corrected[:, :nfit].mean(axis=1)
    residuals = [differences[:, nfit:] - nominal_zero[:, None], corrected[:, nfit:] - corrected_zero[:, None]]
    loss = np.mean(residuals[1] ** 2 - residuals[0] ** 2, axis=0)
    draws = np.random.default_rng(515831).integers(len(loss), size=(4096, len(loss)))
    return {'heldOutRmsMagNominalThenM51Phase': [float(np.sqrt(np.mean(row**2))) for row in residuals],
            'pairedMeanSquaredDeltaMag2': float(loss.mean()),
            'pairedHoldoutBootstrap95Mag2': np.quantile(loss[draws].mean(axis=1), [.025, .975]).tolist(),
            'm51CoefficientsTransferredWithoutRefit': True}


def main(root, sources, originals, vc):
    transfer, astro, m51, split = (json.loads(checked(root / name, digest))
                                    for name, digest in list(PINS.items())[:4])
    order = lambda ident: sha256(f'BKL046_LEO_CFA_PHASE_HOLDOUT_V1:{ident}'.encode()).digest()
    common = [source for source in astro['heldOutIdsCommonToThreeFrames']
              if all(frame[source]['direct']['status'] == 'MEASURED' for frame in transfer['reportFrames'])]
    ids = sorted(common, key=order)
    require(len(set(ids)) == 50 and not set(ids) & set(split['fitIds'] + split['testIds']), 'Cohorts overlap or differ')
    positions, colors, variants = measure(root, sources, originals, vc, ids, astro, transfer)
    require(colors.shape == (3, 50), 'Unexpected frame count')
    rows = []
    for index, (axis, shift) in enumerate(OFFSETS):
        cases = [[items[index] for items in frame] for frame in variants]
        summary = []
        for frame, baseline in zip(cases, colors, strict=True):
            delta = [abs(row['blueMinusRedMag'] - nominal) for row, nominal in zip(frame, baseline, strict=True)
                     if row['status'] == 'MEASURED']
            summary.append({'measured': len(delta), 'p90AbsoluteChangeMag': float(np.quantile(delta, .9))})
        rows.append({'axis': 'xy'[axis], 'shiftNativePixels': shift, 'byFrame': summary})
    coefficients = np.asarray(m51['heldOutPhaseModel']['coefficientsMag'])
    contrast = compare_transfer(positions, colors, coefficients, 25)
    reversal = np.r_[25:50, :25]
    sensitivity = compare_transfer(positions[:, reversal], colors[:, reversal], coefficients, 25)
    return {'schema': 'BKL046_LEO_SUBPIXEL_CFA_TRANSFER_V1', 'nominalMeasurementsReplayed': 150,
            'newRawExposures': 3, 'sameNominalInstrumentAndNight': True, 'fromIndependentField': True,
            'offsetFitStars': 25, 'transferHeldOutStars': 25, 'cases': rows, 'phaseTransfer': contrast,
            'reversedLeoOffsetSplitSensitivityOnly': sensitivity,
            'nativeExecutions': 0, 'scientificClosure': False}


if __name__ == '__main__':
    print(json.dumps(main(*map(Path, sys.argv[1:])), sort_keys=True, allow_nan=False))
