"""Compare aperture concentration on three independent Trifid night pairs."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import numpy as np


WORKSPACE = Path(__file__).resolve().parents[1]
ZEROS = WORKSPACE / 'BKL046-ZTF-Trifida-ZeroPoint-20261209'
COLOUR = WORKSPACE / 'BKL046-ZTF-Trifida-Colore-Tre-Coppie-Riscontro-20261209'
THIRD = WORKSPACE / 'BKL046-ZTF-Trifida-Terza-Coppia-20261209'


def exact(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'Input differs: {path.name}')
    return data


def metric(values):
    return float(np.quantile(np.abs(values), .9, method='linear'))


def numbers(pair, recipes, colours, header):
    by_id = {row['id']: row for row in pair['comparison']['folds'][1]['test']}
    left, right = (header[name] for name in pair['referenceIds'])
    result = []
    for position in range(len(recipes)):
        many = []
        for star in colours:
            hit = by_id[star]['ratios'][position]
            small, large = hit['3'], hit['7']
            if not np.all(np.isfinite([small, large])) or min(small, large) <= 0:
                raise ValueError('Frozen aperture ratio out of domain')
            m_small, m_large = -2.5 * np.log10([small, large])
            calibration = right['zero'] - left['zero'] + (
                right['coefficient'] - left['coefficient']) * colours[star]['gMinusR']
            concentration = m_small - m_large
            if abs((m_small + calibration) - (m_large + calibration) - concentration) > 1e-12:
                raise ValueError('Calibration did not cancel')
            many.append((m_small + calibration, m_large + calibration, concentration))
        result.append(many)
    return np.asarray(result)


def main(root):
    source = ZEROS / 'verifica.py'
    exact(source, 'cc4ef8e69e18f450ab5bc0250305346f4a7e12782a57c3843dc45f483b08390b')
    api = runpy.run_path(str(source))
    old = json.loads(exact(COLOUR / 'riscontro.json',
        '6e7839f2c298befad8603863c4660fce397af25dbcad7a78bdf56057e509dd46'))
    first = json.loads(exact(api['OLD'] / 'riscontro.json',
        'b406d8bda37f35885b4a4b14f672d4d6e01678a54900d7592c1e7354098a5ee9'))['result']
    second = json.loads(exact(api['REPEAT'] / 'riscontro.json',
        'a7cc466dcd951d6cb7d07d66be11367652d5ec371c73ba221a5878befbc435d3'))['result']
    third = json.loads(exact(THIRD / 'riscontro.json',
        '41cbd81d6fe757b044bec8bdea54ddd3da650846519acf6e52c9d348de769ea7'))['result']['result']
    pairs = first, second, third
    if len({stamp[:8] for pair in pairs for stamp in pair['referenceIds']}) != 6:
        raise ValueError('Observation nights overlap')
    if any(pair['state'] != 'COMPLETE' or pair['comparison']['folds'][1]['trainingGroup'] != 1 for pair in pairs):
        raise ValueError('Frozen test folds differ')
    common = set.intersection(*({row['id'] for row in pair['comparison']['folds'][1]['test']} for pair in pairs))
    matches, _, _ = api['match_ps1'](api['load_gaia'](root, common))
    if len(matches) != 6 or old['groups'][1]['commonColourMatches'] != 6:
        raise ValueError('Expected six shared test stars with colours')
    matches = {key: matches[key] for key in sorted(matches)}
    recipes = api['RECIPES']
    observed = np.asarray([numbers(pair, recipes, matches, old['headerByExposure']) for pair in pairs])
    if observed.shape != (3, 3, 6, 3):
        raise ValueError('Unexpected aligned sample dimensions')
    for index, result in enumerate(old['groups'][1]['commonPairs']):
        expected = result['zeroPointAndColour']['recipes']
        for recipe, name in enumerate(recipes):
            for column, radius in enumerate(('3', '7')):
                if abs(metric(observed[index, recipe, :, column]) - expected[name][radius]['p90AbsMag']) > 1e-12:
                    raise ValueError('Published aperture comparison did not reproduce')

    series = observed[:, :, :, 2]
    control, treatment = recipes.index('unconvolved'), recipes.index('trainingMoments')
    results = []
    for index, pair in enumerate(pairs):
        target = series[index]
        # Hold out an entire pair. No star amplitude from this pair is used to
        # estimate the two-pair per-star mean (fixed without a fitted parameter).
        train = [position for position in range(len(pairs)) if position != index]
        predicted = series[train].mean(axis=0)
        recipe_metrics = {
            name: {'medianMag': float(np.median(target[r])), 'p90AbsMag': metric(target[r]),
                   'p90AbsAfterPairTransferMag': metric(target[r] - predicted[r])}
            for r, name in enumerate(recipes)
        }
        def effect(subset):
            return metric(target[treatment, subset]) - metric(target[control, subset])

        omissions = [effect(np.arange(len(matches)) != omitted) for omitted in range(len(matches))]
        results.append({'exposureIds': pair['referenceIds'], 'metrics': recipe_metrics,
                        'empiricalMinusUnconvolvedP90Mag': effect(slice(None)),
                        'leaveOneStarOutDeltaMagRange': [min(omissions), max(omissions)],
                        'leaveOneStarOutReductions': sum(value < 0 for value in omissions)})
    return {'protocol': 'BKL046_ZTF_TRIFID_CONCENTRATION_V1', 'pairs': results, 'sameMatchedStars': len(matches),
            'nights': 6, 'apertureRadiiPixels': [3, 7], 'publishedPhotometryReproduced': True,
            'headerTermsCancel': True, 'newExposures': 0, 'nativeExecutions': 0,
            'absoluteFluxValidation': False, 'scientificClosure': False}


if __name__ == '__main__':
    print(json.dumps(main(Path(sys.argv[1])), sort_keys=True, allow_nan=False))
