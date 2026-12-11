"""Test a fixed quadratic spatial model using nested night holdouts."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from statistics import median
import sys
import warnings

PRIOR = Path("O:/BKL046-ZTF-Residui-Spaziali-Notti-Riservate-20261207")
COLORS = Path("O:/BKL046-ZTF-Colori-PS1-20261207")
PINS = {
    "source": "862e8dfee64b6e625bdf97cf09447171f23b6bdc721203876b71f70b7ae0b3d1",
    "report": "d1eb613dafc258d6ae66f476679eb2ec3cb931dea957312e8123bfc3b5ffaad5",
}
MODES = ("constant", "colorMagnitude", "affinePosition", "quadraticPosition")
RIDGE = .02


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected source: {path.name}")
    return raw


def components(array, mode, np):
    if mode == "colorMagnitude":
        return array[:, :2]
    if mode == "affinePosition":
        return array
    if mode == "quadraticPosition":
        x, y = array[:, 2], array[:, 3]
        return np.column_stack((array, x * x, x * y, y * y))
    raise ValueError("Unexpected model")


def fit(train_nights, train_rows, mode, coordinates, target, np):
    if mode == "constant":
        return None
    data = np.vstack([components(coordinates[day][train_rows], mode, np) for day in train_nights])
    centered = np.concatenate([target[day][train_rows] - np.median(target[day][train_rows])
                               for day in train_nights])
    center, scale = np.mean(data, axis=0), np.std(data, axis=0)
    if np.any(~np.isfinite(scale)) or np.any(scale <= 0):
        raise ValueError("Degenerate training covariates")
    standard = (data - center) / scale
    design = np.column_stack((np.ones(len(data)), standard))
    if mode == "quadraticPosition":
        penalty = np.diag([0, *[RIDGE * len(data)] * standard.shape[1]])
        coefficients = np.linalg.solve(design.T @ design + penalty, design.T @ centered)
    else:
        coefficients, _, rank, _ = np.linalg.lstsq(design, centered, rcond=None)
        if rank != design.shape[1]:
            raise ValueError("Degenerate training design")
    return center, scale, coefficients


def score(parameters, mode, predictor, response, select, center_on, np):
    if parameters is None:
        prediction = np.zeros(len(response))
    else:
        center, scale, coefficients = parameters
        z = (components(predictor, mode, np) - center) / scale
        prediction = np.column_stack((np.ones(len(z)), z)) @ coefficients
    centered_error = (response - np.median(response[center_on])) - (
        prediction - np.median(prediction[center_on])
    )
    return float(np.percentile(np.abs(centered_error[select]), 90) * 1000)


def evaluate(day, sector, dates, sectors, coordinates, target, previous_fold, np):
    past = [other for other in dates if other != day]
    all_rows = np.ones(len(sectors), dtype=bool)
    train_rows = all_rows if sector is None else sectors != sector
    test_rows = all_rows if sector is None else sectors == sector
    scores = {}
    controls = {}
    for mode in MODES:
        within = []
        for inner_day in past:
            inner_training = [d for d in past if d != inner_day]
            estimate = fit(inner_training, train_rows, mode, coordinates, target, np)
            within.append(score(estimate, mode, coordinates[inner_day], target[inner_day],
                                train_rows, train_rows, np))
        scores[mode] = float(np.mean(within))
        estimate = fit(past, train_rows, mode, coordinates, target, np)
        controls[mode] = score(estimate, mode, coordinates[day], target[day], test_rows, all_rows, np)
    comparison = previous_fold["metrics"]["zubercalMinusArchive"]
    for current, legacy in (("constant", "zero"), ("colorMagnitude", "colorMagnitude"),
                            ("affinePosition", "colorMagnitudeAndPosition")):
        if abs(controls[current] - comparison[legacy]["p90AbsMmag"]) > 1e-8:
            raise ValueError(f"Primary scoring replay differs: {current}")
    chosen = min(MODES, key=scores.get)
    return dict(night=day, sector=sector, heldOutStars=int(test_rows.sum()),
                innerTrainingP90Mmag=scores, selectedFromInner=chosen,
                selectedOuterP90Mmag=controls[chosen], fixedOuterP90Mmag=controls)


def summarize(folds):
    return dict(folds=len(folds),
                fixedMedianP90Mmag={mode: median(row["fixedOuterP90Mmag"][mode] for row in folds)
                                    for mode in MODES},
                nestedMedianP90Mmag=median(row["selectedOuterP90Mmag"] for row in folds),
                selections={mode: sum(row["selectedFromInner"] == mode for row in folds) for mode in MODES},
                nestedWinsVersusConstant=sum(row["selectedOuterP90Mmag"] <
                                              row["fixedOuterP90Mmag"]["constant"] for row in folds))


def run(output):
    source = PRIOR / "misura.py"
    prior = json.loads(checked(PRIOR / "riscontro.json", PINS["report"]))
    if not prior["commonAcrossAllFourNights"] or prior["nativeExecutions"] or prior["scientificClosures"]:
        raise ValueError("Unexpected report scope")
    bank = {"__name__": "pinned_spatial_module", "__file__": str(source)}
    exec(compile(checked(source, PINS["source"]), str(source), "exec"), bank)
    helper = bank["controls"](COLORS)
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning, WCS
    warnings.filterwarnings("ignore", category=FITSFixedWarning)

    records = bank["paired_rows"](helper, COLORS, np, WCS, fits)
    fields = {}
    for field, (dates, sectors, coordinates, response) in records.items():
        target = {day: rows[:, 2] for day, rows in response.items()}
        previous = prior["fields"][field]
        if len(sectors) != previous["commonStars"]:
            raise ValueError(f"Matched stars differ: {field}")
        modes = {
            "heldNight": list(product(dates, [None])),
            "heldNightAndSector": list(product(dates, previous["eligibleSectors"])),
        }
        scenarios = {}
        for mode, partitions in modes.items():
            previous_folds = {(row["heldOutNight"], row["heldOutSector"]): row for row in previous[mode]["folds"]}
            if set(partitions) != set(previous_folds):
                raise ValueError("Old and new partitions differ")
            folds = [evaluate(day, sector, dates, sectors, coordinates, target, previous_folds[day, sector], np)
                     for day, sector in partitions]
            scenarios[mode] = dict(summary=summarize(folds), folds=folds)
        fields[field] = dict(commonStars=len(sectors), scenarios=scenarios)
    report = dict(schema="BKL046_ZTF_ZUBERCAL_NESTED_QUADRATIC_V1", fields=fields,
                  sources=PINS, fixedRidgePerTrainingRow=RIDGE, matchedOriginalFoldMetrics=True,
                  remainingNativeProof=True, nativeExecutions=0, scientificClosures=0)
    raw = (json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if output.exists():
        if output.read_bytes() != raw:
            raise ValueError("Replay differs")
    else:
        with output.open("xb") as writer:
            writer.write(raw)
    print(sha256(raw).hexdigest())


if __name__ == "__main__":
    run(Path(sys.argv[1]))
