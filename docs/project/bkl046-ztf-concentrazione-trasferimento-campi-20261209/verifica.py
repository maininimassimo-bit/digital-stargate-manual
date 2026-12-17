"""Compare fixed aperture-concentration recipes across Orion and the Trifid."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import numpy as np


WORKSPACE = Path(__file__).resolve().parents[1]
ORION = WORKSPACE / 'BKL046-MARS-ZTF-Orion-Rapporto-Aperture-20261209'
TRIFID = WORKSPACE / 'BKL046-ZTF-Trifida-Concentrazione-Tre-Coppie-20261209'
RECIPES = ('unconvolved', 'header', 'trainingMoments')
MAG_PER_LOG = 2.5 / np.log(10)
DRAWS = 8192
SEED = 428429


def exact(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'Input differs: {path.name}')
    return data


def metric(values):
    return np.quantile(np.abs(values), .9, axis=-1, method='linear')


def compare(root):
    source = ORION / 'verifica.py'
    exact(source, '109e46c22a072065031a5af63973283e1e5d53a35648e04885b09d46e22bba0f')
    oracle = runpy.run_path(str(source))
    old = json.loads(exact(ORION / 'riscontro.json',
        'c700d85eacc91aecd5c83d84540eb9119ae03edd6de06dc81c233a4af9c447b2'))
    if oracle['main'](root) != old:
        raise ValueError('Published Orion result did not reproduce')
    previous = json.loads(exact(TRIFID / 'riscontro.json',
        '1aa146292d3847313b2de9ecae9fce4b3065aabd622bac6e66a52a982f0640d0'))
    if previous['sameMatchedStars'] != 6 or previous['nights'] != 6 or not previous['headerTermsCancel']:
        raise ValueError('Unexpected Trifid sample')
    original, support = oracle['load'](root)
    [orion] = [row for row in original['fields'] if row['field'] == 'Orion']
    pairs = orion['pairs']
    names = {name[:8] for pair in pairs for name in pair['referenceIds']}
    trifid_names = {name[:8] for pair in previous['pairs'] for name in pair['exposureIds']}
    if len(names) != 4 or len(trifid_names) != 6 or names & trifid_names:
        raise ValueError('Pair dates are not disjoint')
    random = np.random.default_rng(SEED)
    orion_array, experiments = [], []
    for spec, archived in zip(support['folds'], old['folds'], strict=True):
        ids = spec['heldOutIds']
        cube = []
        for pair in pairs:
            [fold] = [row for row in pair['comparison']['folds'] if row['trainingGroup'] == spec['trainingGroup']]
            rows = {row['id']: row for row in fold['test']}
            cube.append([[-MAG_PER_LOG * oracle['values'](rows[star], fold, recipe)[0] for star in ids]
                         for recipe in range(len(RECIPES))])
        cube = np.asarray(cube)
        scores = metric(cube)
        published = MAG_PER_LOG * np.asarray([row['p90AbsoluteLogGrowthByPair'] for row in archived['recipes']]).T
        if not np.allclose(scores, published, atol=1e-13, rtol=0):
            raise ValueError('Magnitude conversion does not match Orion P90')
        orion_array.extend(scores)
        subsamples = np.asarray([random.choice(len(ids), 6, replace=False) for _ in range(DRAWS)])
        # Each draw uses the same star indices for both pairs and every recipe.
        # These overlapping draws check sensitivity and do not estimate a field population.
        small = metric(np.take(cube, subsamples, axis=-1))
        difference = small[:, 2, :] - small[:, 0, :]
        against_header = small[:, 2, :] - small[:, 1, :]
        experiments.append({'trainingGroup': spec['trainingGroup'], 'originalStars': len(ids),
            'equalSupportStars': 6, 'overlappingDraws': DRAWS,
            'fractionEmpiricalBeatsUnfilteredByPair': np.mean(difference < 0, axis=1).tolist(),
            'fractionEmpiricalBeatsHeaderByPair': np.mean(against_header < 0, axis=1).tolist(),
            'empiricalMinusUnfilteredQuantilesMagByPair': np.quantile(difference, [.05,.5,.95], axis=-1).T.tolist()})

    samples = {
        'Orion': np.asarray(orion_array),
        'Trifid': np.asarray([[row['metrics'][name]['p90AbsMag'] for name in RECIPES] for row in previous['pairs']]),
    }
    cross = {}
    for train, held in (('Orion','Trifid'), ('Trifid','Orion')):
        fit = np.median(samples[train], axis=0)
        test = np.median(samples[held], axis=0)
        chosen, local = int(np.argmin(fit)), int(np.argmin(test))
        cross[train] = {'selectedRecipe': RECIPES[chosen], 'selectionMedianP90Mag': dict(zip(RECIPES, fit.tolist())),
                       'heldOutField': held, 'heldOutMedianP90Mag': dict(zip(RECIPES, test.tolist())),
                       'heldOutLocalWinner': RECIPES[local],
                       'heldOutP90RegretMag': float(test[chosen] - test[local])}
    return {'protocol': 'BKL046_ZTF_APERTURE_CONCENTRATION_CROSS_FIELD_V1',
            'separateFields': 2, 'distinctNights': len(names | trifid_names), 'radiusPixels': [3, 7],
            'orionSixStarSensitivity': experiments, 'recipeSelectionTransfer': cross,
            'perFieldRowsP90Mag': {field: rows.tolist() for field, rows in samples.items()},
            'recipesInRowOrder': list(RECIPES), 'orionReplayReproduced': True,
            'trifidVerifiedResultReused': True, 'sameFilterBandAssumed': False,
            'absoluteFluxValidation': False, 'nativeExecutions': 0, 'newExposures': 0, 'scientificClosure': False}


if __name__ == '__main__':
    print(json.dumps(compare(Path(sys.argv[1])), sort_keys=True, allow_nan=False))
