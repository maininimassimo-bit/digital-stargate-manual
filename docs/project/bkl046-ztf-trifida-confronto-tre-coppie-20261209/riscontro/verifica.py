"""Compare verified Trifid observations on complete and common held-out rosters."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import runpy

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "first": ("BKL046-ZTF-Trifida-Fotometria-Centro-20261209/riscontro.json",
              "b406d8bda37f35885b4a4b14f672d4d6e01678a54900d7592c1e7354098a5ee9"),
    "second": ("BKL046-ZTF-Trifida-Ritagli-Estesi-20261209/riscontro.json",
               "a7cc466dcd951d6cb7d07d66be11367652d5ec371c73ba221a5878befbc435d3"),
    "third": ("BKL046-ZTF-Trifida-Terza-Coppia-20261209/riscontro.json",
              "41cbd81d6fe757b044bec8bdea54ddd3da650846519acf6e52c9d348de769ea7"),
    "helper": ("BKL046-ZTF-Trifida-Centro-Influenza-Riscontro-20261209/verifica.py",
               "4e94ddfacdc64948390980265e7d3b66c6b052251b5e4e94333152a755493786"),
}
RECIPES = ("unconvolved", "header", "trainingMoments")


def pinned(key):
    path, pin = PINS[key]
    raw = (ROOT / path).read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Frozen source differs: {key}")
    return raw


def p90(fold):
    return {recipe: {"shape": record["testMomentDifferenceArcsec2"]["p90Abs"],
                     **{radius: record["flux"][radius]["p90Abs"] for radius in ("3", "7")}}
            for recipe, record in fold["statistics"].items()}


def comparison(fold, ids, subset):
    selected = subset(fold, ids, RECIPES)
    result = p90(selected)
    if len(ids) == len(fold["test"]):
        expected = p90(fold)
        if set(result) != set(expected) or not all(
                np.isclose(value, expected[recipe][metric], rtol=0, atol=1e-14)
                for recipe, metrics in result.items() for metric, value in metrics.items()):
            raise ValueError("Frozen statistics differ")
    return result


def main():
    pinned("helper")
    subset = runpy.run_path(str(ROOT / PINS["helper"][0]))["common_subset"]
    first, second, third = (json.loads(pinned(key)) for key in ("first", "second", "third"))
    if (len(first["historicalFieldExposuresExcludingTrueCentre"]) != 4
            or not second["sameCentreAndSelection"] or not second["independentNightPairs"]
            or third["independentNewExposures"] != 2 or third["receipt"]["pair"] != ["20250510418773", "20250607376458"]):
        raise ValueError("Wrong centre or visit set")
    pairs = [row["comparison"]["folds"] for row in (first["result"], second["result"], third["result"]["result"])]
    full, common = [], []
    for group, folds in enumerate(zip(*pairs, strict=True)):
        if any(fold["trainingGroup"] != group or not fold["statistics"] for fold in folds):
            raise ValueError("Partition differs")
        rosters = [{row["id"] for row in fold["test"]} for fold in folds]
        if any(len(ids) != fold["commonPhotometricTest"] or len(ids) != len(fold["test"])
               for ids, fold in zip(rosters, folds, strict=True)):
            raise ValueError("Incomplete held-out roster")
        full.append([{"holdout": len(ids), "p90": comparison(fold, ids, subset)}
                     for ids, fold in zip(rosters, folds, strict=True)])
        for group_size in (2, 3):
            for indices in combinations(range(len(folds)), group_size):
                ids = set.intersection(*(rosters[i] for i in indices))
                common.append({"group": group, "pairs": [i + 1 for i in indices], "holdout": len(ids),
                    "p90ByPair": [comparison(folds[i], ids, subset) for i in indices] if len(ids) >= 5 else []})
    return {"schema": "BKL046_TRIFID_THREE_PAIRS_COMMON_ROSTER_V1", "visitNights": 6,
            "sourcePins": {key: pair[1] for key, pair in PINS.items()},
            "originalMetricsReproduced": True, "fullByGroup": full, "common": common,
            "newExposures": 0, "nativeExecutions": 0, "scientificClosure": False}


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, allow_nan=False))