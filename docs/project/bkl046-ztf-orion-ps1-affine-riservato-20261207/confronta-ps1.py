"""Compare visit-specific PS1 calibration on held-out Orion stars."""
import csv
from hashlib import sha256
from io import StringIO
import json
from math import cos, fsum, radians
from pathlib import Path
import runpy
from statistics import median, quantiles
import sys


PINS = {
    "geometria.py": "d84bdd7cf5457acfda00cb3432a2799ca94b8ab4c8cbf6aa7747c26639424ae8",
    "scalare.json": "8f0dc83b1b412a4c34ae7e838460704340128d437d323e46545317397c6533a8",
}
MODELS = ("empirical", "gaussian")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def check(base, name):
    path = base / name
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == PINS[name], "SOURCE_PIN:" + name)
    return raw


def endpoints(raw, predicted):
    r = [abs(a - b) for a, b in zip(raw, predicted, strict=True)]
    return dict(median=median(r), p90=quantiles(r, n=10, method="inclusive")[-1])


def main(base):
    check(base, "geometria.py")
    h = runpy.run_path(str(base / "geometria.py"))
    fixed = json.loads(check(base, "scalare.json"))
    require(fixed["schema"] == "BKL046_ORION_PS1_HELDOUT_CALIBRATION_V1"
            and fixed["sharedStars"] == 79 and fixed["nativeExecutions"] == 0,
            "SCALAR_REFERENCE_SCOPE")
    positions, pairs, common, modes = h["measurements"](base)
    require(modes == MODELS, "MODEL_SCOPE")
    catalogue = {row["objID"]: float(row["rMeanPSFMag"]) for row in
                 csv.DictReader(StringIO(h["pinned"](base, "ps1.csv")))}
    source = json.loads(h["pinned"](base, "fotometria.json"))
    photo = {tuple(pair["visits"]): {r["id"]: r for r in pair["measurements"]} for pair in source["pairs"]}
    require(set(pairs) == set(photo), "PAIR_ROSTER")
    require(all(photo[visits][ident]["ps1r"] == catalogue[ident]
                for visits in pairs for ident in common), "CATALOG_REFERENCE_MISMATCH")
    output = {}
    replay = 0
    for strategy in ("blocked", "interleaved"):
        folds = {}
        for axis, coord in (("ra", 0), ("dec", 1)):
            ranked = sorted(common, key=lambda identifier: (positions[identifier][coord], identifier))
            lower, upper = ((ranked[:39], ranked[39:]) if strategy == "blocked"
                            else (ranked[1::2], ranked[::2]))
            for fold, training, held in (("low", lower, upper), ("high", upper, lower)):
                require(set(training).isdisjoint(held) and set(training + held) == common, "FOLD_SCOPE")
                prior = fixed["partitions"][axis][fold]
                if strategy == "blocked":
                    require(training == prior["trainingIds"] and held == prior["heldIds"], "FOLD_REPLAY")
                ra, dec = [fsum(positions[ident][i] for ident in training) / len(training) for i in (0, 1)]
                basis = lambda ident: (1, (positions[ident][0] - ra) * cos(radians(dec)),
                                      positions[ident][1] - dec)
                t, ht = h["project"]([basis(ident) for ident in training], [basis(ident) for ident in held])
                records = []
                for visits, old in zip(pairs, prior["pairs"], strict=True):
                    require(tuple(old["visits"]) == visits, "PAIR_ORDER")
                    for side, visit in zip(("first", "second"), visits, strict=True):
                        results = {}
                        for mode in MODELS:
                            mags = photo[visits]
                            y = [mags[ident][side][mode] - catalogue[ident] for ident in training]
                            test = [mags[ident][side][mode] - catalogue[ident] for ident in held]
                            coeff = [h["dot"](column, y) for column in t]
                            results[mode] = dict(
                                scalarMedian=endpoints(test, [median(y)] * len(held)),
                                scalarMean=endpoints(test, [fsum(y)/len(y)] * len(held)),
                                affine=endpoints(test, [h["dot"](coeff, row) for row in zip(*ht, strict=True)]),
                            )
                            if strategy == "blocked":
                                require(results[mode]["scalarMedian"]["median"] ==
                                        old["fits"][mode]["versusPS1"][side]["sameExposureCalibration"]["medianAbsolute"],
                                        "SCALAR_REPLAY")
                                replay += 1
                        records.append(dict(visit=visit, results=results))
                folds[f"{axis}-{fold}"] = records
        summaries = {}
        for mode in MODELS:
            summaries[mode] = {}
            for ref in ("scalarMedian", "scalarMean"):
                scores = {}
                for metric in ("median", "p90"):
                    differences = [row["results"][mode]["affine"][metric] - row["results"][mode][ref][metric]
                                   for records in folds.values() for row in records]
                    scores[metric] = dict(improved=sum(x < -1e-12 for x in differences),
                                          worsened=sum(x > 1e-12 for x in differences),
                                          medianDelta=median(differences))
                summaries[mode][ref] = scores
        require(sum(len(record) for record in folds.values()) == 16, "VISIT_FOLD_SCOPE")
        output[strategy] = dict(folds=folds, summaries=summaries, visitFolds=16)
    require(replay == 32, "SCALAR_REPLAY_COUNT")
    return dict(schema="BKL046_ZTF_ORION_PS1_HELDOUT_AFFINE_V1", commonStars=len(common),
                sourcePins={**PINS, **h["SOURCE_PINS"]}, scalarEndpointsReplayed=replay,
                trainingOnlyFit=True, strategies=output, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    result = main(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("xb") as stream:
        stream.write((json.dumps(result, indent=2, allow_nan=False, sort_keys=True) + "\n").encode())
