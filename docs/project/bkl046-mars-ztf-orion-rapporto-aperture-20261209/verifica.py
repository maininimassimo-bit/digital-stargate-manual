"""Compare scale-free aperture growth on the fixed four-night Orion sample."""

from hashlib import sha256
import json
from math import isclose, isfinite, log
from pathlib import Path
import sys

import numpy as np


KINDS = ('unconvolved', 'header', 'trainingMoments')
NAMES = ('BKL046-MARS-ZTF-notti-indipendenti-20261206', 'BKL046-MARS-ZTF-Orion-supporto-inter-notti-20261206')
PINS = ('9a8328322bfe1db17a3a8766b88b96d2b2d4a0d9d7371a09b0180bc3f5df6486',
        '748c95d25bdcc44db39c4f2dcb906e292abcca5cdcfdc9638ed9496f0b52405b')


def load(archive):
    result = []
    for folder, digest in zip(NAMES, PINS, strict=True):
        raw = (archive / folder / 'riscontro.json').read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError(f'Archived input differs: {folder}')
        result.append(json.loads(raw))
    return result


def values(row, fold, i):
    scales = fold['statistics'][KINDS[i]]['trainFluxScale']
    ratio = row['ratios'][i]
    if not all(isfinite(ratio[key]) and ratio[key] > 0 and isfinite(scales[key]) and scales[key] > 0
               for key in ('3', '7')):
        raise ValueError('Nonpositive or invalid aperture ratio')
    growth = log(ratio['3']) - log(ratio['7'])
    # Multiplying both aperture ratios by the same reference scale cancels.
    common = scales['7']
    scaled = log(ratio['3'] / common) - log(ratio['7'] / common)
    if not isclose(growth, scaled, abs_tol=1e-14, rel_tol=0):
        raise ValueError('Common scale did not cancel')
    return growth, abs(row['moments'][i]), abs(ratio['3'] / scales['3'] - 1), abs(ratio['7'] / scales['7'] - 1)


def one_fold(spec, pairs):
    indexes, sectors, measurements = [], [], []
    ids = spec['heldOutIds']
    for pair, previous in zip(pairs, spec['pairMetrics'], strict=True):
        [fold] = [row for row in pair['comparison']['folds'] if row['trainingGroup'] == spec['trainingGroup']]
        found = {row['id']: row for row in fold['test']}
        if len(found) != len(fold['test']):
            raise ValueError('Duplicate star in frozen holdout')
        indexes.append(set(found))
        sector = {row['id']: tuple(row['sector']) for row in pair['empiricalMoments']['stars']}
        sectors.append([sector[source] for source in ids])
        cube = np.asarray([[values(found[source], fold, i) for source in ids] for i in range(len(KINDS))])
        for i, recipe in enumerate(KINDS):
            for j, field in enumerate(('momentArcsec2P90', 'fluxRadius3P90', 'fluxRadius7P90'), start=1):
                if not isclose(float(np.quantile(cube[i, :, j], .9)), previous['p90'][recipe][field], abs_tol=1e-12, rel_tol=0):
                    raise ValueError('Frozen photometry or PSF summaries do not replay')
        measurements.append(cube[:, :, 0])
    if sorted(indexes[0] & indexes[1]) != ids or len(ids) != spec['sharedStars'] or sectors[0] != sectors[1]:
        raise ValueError('Frozen support differs')
    cube = np.asarray(measurements)
    sectors = sectors[0]
    unique = sorted(set(sectors))
    all_sectors = np.asarray(sectors)
    rows = []
    for i, recipe in enumerate(KINDS):
        growth = cube[:, i, :]
        rows.append({'recipe': recipe, 'medianSignedLogGrowthByPair': np.median(growth, axis=1).tolist(),
                     'p90AbsoluteLogGrowthByPair': np.quantile(abs(growth), .9, axis=1).tolist()})
    comparisons = []
    for i, control in enumerate(KINDS[:2]):
        error = abs(cube[:, 2, :]) - abs(cube[:, i, :])
        deltas = []
        for missing in unique:
            keep = np.any(all_sectors != missing, axis=1)
            empirical, original = abs(cube[:, 2, keep]), abs(cube[:, i, keep])
            deltas.append(np.quantile(empirical, .9, axis=1) - np.quantile(original, .9, axis=1))
        delta = np.asarray(deltas)
        overall = np.quantile(abs(cube[:, 2, :]), .9, axis=1) - np.quantile(abs(cube[:, i, :]), .9, axis=1)
        comparisons.append({'control': control, 'p90DeltaByPair': overall.tolist(),
            'pairWinsOnSameStarBothNights': int((error < 0).all(axis=0).sum()),
            'leaveOneSectorOutByPair': [{'minimum': float(col.min()), 'maximum': float(col.max()),
                                        'reductions': int((col < 0).sum())} for col in delta.T]})
    return {'trainingGroup': spec['trainingGroup'], 'stars': len(ids), 'sectors': len(unique),
            'recipes': rows, 'comparedWithTrainingMoments': comparisons}


def main(archive):
    observations, support = load(archive)
    [field] = [item for item in observations['fields'] if item['field'] == 'Orion']
    pairs = field['pairs']
    if len(pairs) != 2 or len({ref[:8] for pair in pairs for ref in pair['referenceIds']}) != 4:
        raise ValueError('Expected two disjoint night pairs')
    [first, second] = support['folds']
    if set(first['heldOutIds']) & set(second['heldOutIds']):
        raise ValueError('Expected distinct held-out spatial folds')
    return {'schema': 'BKL046_MARS_ORION_APERTURE_GROWTH_V1', 'folds': [one_fold(part, pairs) for part in support['folds']],
            'commonMultiplicativeScaleCancels': True, 'preservedFrozenPhotometryAndPSF': True,
            'sameFieldFourNights': True, 'nativeExecutions': 0, 'scientificClosure': False}


if __name__ == '__main__':
    print(json.dumps(main(Path(sys.argv[1])), sort_keys=True, allow_nan=False))
