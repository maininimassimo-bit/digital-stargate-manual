"""Transfer the held-out scalar/affine comparison to the separate Orion field."""
import csv
from hashlib import sha256
from io import StringIO
import json
from math import cos, fsum, isfinite, radians, sqrt
from pathlib import Path
from statistics import median, quantiles
import sys


SOURCE_PINS = {
    "fotometria.json": "54ebcd8844687a58f7118787c1e58acc1e4680059a21e63e0527cd02a752b0d6",
    "ps1.csv": "98b85bc4c4ccfad644f0db1cec28b6ba984c7e6acba714350ad05bd5a76008b3",
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(base, name):
    raw = (base / name).read_bytes()
    require(sha256(raw).hexdigest() == SOURCE_PINS[name], "SOURCE_PIN:" + name)
    return raw.decode("utf-8-sig")


def dot(x, y):
    return fsum(a * b for a, b in zip(x, y, strict=True))


def project(training, held):
    """Orthonormalize the three fitted columns and reuse the transform on held stars."""
    train_vectors = []
    held_vectors = []
    for tc, hc in zip(zip(*training, strict=True), zip(*held, strict=True), strict=True):
        t, h = list(tc), list(hc)
        for previous_t, previous_h in zip(train_vectors, held_vectors, strict=True):
            weight = dot(previous_t, t)
            t = [a - weight*b for a, b in zip(t, previous_t, strict=True)]
            h = [a - weight*b for a, b in zip(h, previous_h, strict=True)]
        norm = sqrt(dot(t, t))
        require(norm > 1e-10, "SINGULAR_GEOMETRY")
        train_vectors.append([x / norm for x in t])
        held_vectors.append([x / norm for x in h])
    require(all(abs(dot(a, b) - int(i == j)) < 1e-11
                for i, a in enumerate(train_vectors) for j, b in enumerate(train_vectors)),
            "NONORTHOGONAL_BASIS")
    return train_vectors, held_vectors


def measurements(base):
    photometry = json.loads(pinned(base, "fotometria.json"))
    require(photometry["nativeExecutions"] == photometry["scientificClosures"] == 0
            and photometry["catalogRows"] == 2000, "SOURCE_SCOPE")
    positions = {}
    for row in csv.DictReader(StringIO(pinned(base, "ps1.csv"))):
        identifier = row["objID"]
        require(identifier not in positions, "DUPLICATE_CATALOG_ROW")
        positions[identifier] = (float(row["raMean"]), float(row["decMean"]))
    require(len(positions) == photometry["catalogRows"], "CATALOG_ROSTER")
    pairs = {}
    modes = ("empirical", "gaussian")
    for pair in photometry["pairs"]:
        visits = tuple(pair["visits"])
        require(len(visits) == 2 and visits not in pairs, "PAIR_ROSTER")
        rows = {}
        for star in pair["measurements"]:
            identifier = star["id"]
            require(identifier not in rows and identifier in positions, "DUPLICATE_OR_UNKNOWN_STAR")
            rows[identifier] = {mode: star["second"][mode] - star["first"][mode] for mode in modes}
            require(all(isfinite(value) for value in rows[identifier].values()), "NONFINITE_MAG")
        pairs[visits] = rows
    common = set.intersection(*(set(rows) for rows in pairs.values()))
    require(len(common) == 79 and len(pairs) == 2
            and len({visit for pair in pairs for visit in pair}) == 4, "MATCHED_SCOPE")
    return positions, pairs, common, modes


def main(base):
    positions, pairs, common, modes = measurements(base)
    output = {}
    for strategy in ("blocked", "interleaved"):
        folds = {}
        for axis, coordinate in (("ra", 0), ("dec", 1)):
            ranked = sorted(common, key=lambda identifier: (positions[identifier][coordinate], identifier))
            lower, upper = ((ranked[:39], ranked[39:]) if strategy == "blocked"
                            else (ranked[1::2], ranked[::2]))
            for fold, training, held in (("39", lower, upper), ("40", upper, lower)):
                require(not set(training).intersection(held) and set(training + held) == common,
                        "FOLD_SCOPE")
                ra, dec = [fsum(positions[identifier][i] for identifier in training) / len(training)
                           for i in (0, 1)]
                bas = lambda ident: (1, (positions[ident][0] - ra) * cos(radians(dec)),
                                     positions[ident][1] - dec)
                t, h = project([bas(ident) for ident in training], [bas(ident) for ident in held])
                leverage_t, leverage_h = ([dot(row, row) for row in zip(*columns, strict=True)]
                                          for columns in (t, h))
                require(abs(fsum(leverage_t)-3) < 1e-10, "TRAINING_LEVERAGE")
                records = []
                for visits, data in pairs.items():
                    result = {}
                    for mode in modes:
                        y = [data[ident][mode] for ident in training]
                        predictions = [dot([dot(col, y) for col in t], row) for row in zip(*h, strict=True)]
                        measured = [data[ident][mode] for ident in held]
                        zero = median(y)
                        scalar = [abs(m - zero) for m in measured]
                        affine = [abs(m - p) for m, p in zip(measured, predictions, strict=True)]
                        result[mode] = {key: dict(median=median(values),
                                                 p90=quantiles(values, n=10, method="inclusive")[-1])
                                        for key, values in (("scalar", scalar), ("affine", affine))}
                    records.append(dict(visits=visits, results=result))
                folds[f"{axis}-{fold}"] = dict(training=training, held=held,
                    heldAboveTrainingLeverage=sum(x > max(leverage_t) for x in leverage_h), pairs=records)
        summaries = {}
        for mode in modes:
            summaries[mode] = {}
            for metric in ("median", "p90"):
                deltas = [row["results"][mode]["affine"][metric] - row["results"][mode]["scalar"][metric]
                          for fold in folds.values() for row in fold["pairs"]]
                summaries[mode][metric] = dict(improved=sum(value < -1e-12 for value in deltas),
                    worsened=sum(value > 1e-12 for value in deltas), medianDelta=median(deltas))
        output[strategy] = dict(folds=folds, summaries=summaries, pairFolds=8,
            evaluatedOccurrences=2*sum(len(fold["held"]) for fold in folds.values()),
            aboveTrainingLeverage=2*sum(fold["heldAboveTrainingLeverage"] for fold in folds.values()))
    return dict(schema="BKL046_ZTF_ORION_HELDOUT_ZERO_TRANSFER_V1", commonStars=len(common),
                sourcePins=SOURCE_PINS, trainingOnlyFit=True, strategies=output,
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    result = main(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("xb") as stream:
        stream.write((json.dumps(result, indent=2, allow_nan=False, sort_keys=True) + "\n").encode())
