"""Replay paired Orion metrics and test whether a recipe ranking transfers between nights."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import numpy as np


PREVIOUS = Path(__file__).resolve().parents[1] / 'BKL046-MARS-ZTF-Orion-Rapporto-Aperture-20261209/verifica.py'
PIN = '109e46c22a072065031a5af63973283e1e5d53a35648e04885b09d46e22bba0f'
METRICS = ('absoluteLogApertureGrowth', 'absoluteMomentArcsec2', 'relativeFluxErrorRadius3', 'relativeFluxErrorRadius7')


def compare(cube, recipes):
    p90 = np.quantile(cube, .9, axis=1)
    records = []
    for metric, scores in enumerate(p90.T):
        best = int(np.argmin(scores))
        records.append(dict(metric=METRICS[metric], best=recipes[best],
                            p90ByRecipe=dict(zip(recipes, scores.tolist(), strict=True))))
    return records


def transfer(cube, sectors, recipes):
    # The chosen recipe depends only on the source pair. The two directions are reported separately.
    stats = [compare(row, recipes) for row in cube]
    output = []
    for source, target in ((0, 1), (1, 0)):
        rows = []
        z_labels = sorted(set(sectors))
        for index, name in enumerate(METRICS):
            first, second = stats[source][index], stats[target][index]
            selected = first['best']
            comparator = recipes[0]
            target_scores = second['p90ByRecipe']
            observed = target_scores[selected] - target_scores[comparator]
            omissions = []
            for sector in z_labels:
                keep = [i for i, label in enumerate(sectors) if label != sector]
                source_scores = np.quantile(cube[source][:, keep, index], .9, axis=1)
                winner = int(np.argmin(source_scores))
                test_scores = np.quantile(cube[target][:, keep, index], .9, axis=1)
                omissions.append((winner, float(test_scores[winner] - test_scores[0])))
            rows.append(dict(metric=name, chosen=selected, targetBest=second['best'],
                targetP90DeltaVsUnconvolved=float(observed),
                targetP90Regret=float(target_scores[selected] - target_scores[second['best']]),
                omittedSectorSelections={recipe: sum(recipes[winner] == recipe for winner, _ in omissions)
                                         for recipe in recipes},
                omittedSectorTargetReductions=sum(value < 0 for _, value in omissions),
                omittedSectorTargetIncreases=sum(value > 0 for _, value in omissions)))
        output.append(dict(sourcePair=source + 1, targetPair=target + 1, metrics=rows))
    return stats, output


def joint(cube):
    rows = []
    for pair in cube:
        reduced = pair[2] < pair[0]
        rows.append(dict(stars=int(len(reduced)), allFourReduced=int(reduced.all(axis=1).sum()),
            growthReduced=int(reduced[:, 0].sum()), bothFluxErrorsReduced=int(reduced[:, 2:].all(axis=1).sum()),
            growthReducedButAtLeastOneFluxErrorIncreased=int(
                (reduced[:, 0] & (pair[2, :, 2:] > pair[0, :, 2:]).any(axis=1)).sum())))
    return rows


def main(archive):
    if sha256(PREVIOUS.read_bytes()).hexdigest() != PIN:
        raise ValueError('Frozen aperture replay differs')
    previous = runpy.run_path(str(PREVIOUS))
    previous['main'](archive)
    observations, support = previous['load'](archive)
    [field] = [row for row in observations['fields'] if row['field'] == 'Orion']
    pairs = field['pairs']
    recipes = previous['KINDS']
    output = []
    for spec in support['folds']:
        stars = spec['heldOutIds']
        cubes, sector_lists = [], []
        for pair in pairs:
            [fold] = [row for row in pair['comparison']['folds'] if row['trainingGroup'] == spec['trainingGroup']]
            table = {row['id']: row for row in fold['test']}
            cube = np.abs(np.asarray([[previous['values'](table[source], fold, recipe)
                for source in stars] for recipe in range(len(recipes))]))
            if not np.isfinite(cube).all() or cube.shape != (3, len(stars), 4):
                raise ValueError('Unexpected frozen metric matrix')
            cubes.append(cube)
            sectors = {row['id']: tuple(row['sector']) for row in pair['empiricalMoments']['stars']}
            sector_lists.append([sectors[source] for source in stars])
        if sector_lists[0] != sector_lists[1]:
            raise ValueError('Frozen spatial support differs')
        cube = np.asarray(cubes)
        stats, ranking = transfer(cube, sector_lists[0], recipes)
        output.append(dict(trainingGroup=spec['trainingGroup'], stars=len(stars), p90ByNightPair=stats,
                           recipeTransfer=ranking, starLevelTradeoff=joint(cube)))
    return dict(schema='BKL046_ORION_ZTF_APERTURE_RECIPE_TRANSFER_V1', folds=output,
        nightPairs=[pair['referenceIds'] for pair in pairs], frozenReplayVerified=True,
        targetUsedForRecipeSelection=False, metricFluxReference='separate training scale per radius and pair',
        absoluteFluxValidation=False, nativeExecutions=0, scientificClosure=False)


if __name__ == '__main__':
    print(json.dumps(main(Path(sys.argv[1])), sort_keys=True, allow_nan=False))
