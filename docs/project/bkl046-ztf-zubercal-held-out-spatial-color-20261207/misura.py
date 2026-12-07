"""Test spatial transfer of PS1-referenced photometric residuals to omitted nights and sectors."""
from hashlib import file_digest, sha256
from itertools import product
import json
from pathlib import Path
import sys

COLOR_ROOT = Path("O:/BKL046-ZTF-Colori-PS1-20261207")
PINS = {
    "colorSource": "575ebb2fb63cc07cd3cb4794b81fed1520749c81570bac6b864df44b05ad831e",
    "colorReport": "b4ccbcb8924691a5981c466b867f4ded527469893c08b9179db0a2871206db65",
}
NAMES = ("archiveWithPs1Color", "zubercal", "zubercalMinusArchive")
MIN_SECTOR = 15


def load(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected source: {path.name}")
    return raw


def controls(root):
    code = root / "misura.py"
    source = load(code, PINS["colorSource"])
    report = json.loads(load(root / "riscontro.json", PINS["colorReport"]))
    if not report["originalPairReportReplayExact"] or report["nativeExecutions"] or report["scientificClosures"]:
        raise ValueError("Unexpected color report scope")
    namespace = {"__name__": "pinned_ps1", "__file__": str(code)}
    exec(compile(source, str(code), "exec"), namespace)
    return namespace


def paired_rows(helper, root, np, WCS, fits):
    matched = helper["original_matches"]()
    if any(len(r[0]) != 4 for r in matched.values()):
        raise ValueError("Four nights are required per field")
    catalogues = helper["ps1_catalogues"](root)
    captures = {}
    for field, (observations, coefficients, coords) in matched.items():
        epochs = list(observations)
        ids = sorted(set.intersection(*(set(group) for group in observations.values())))
        stars = []
        for source in ids:
            row = catalogues[field].get(source)
            if row is None:
                continue
            sectors = [observations[v][source][2] for v in epochs]
            if len(set(sectors)) != 1:
                continue
            color = helper["color_record"](row, coords[epochs[0]][source], coords[epochs[1]][source], np)
            if color is None or helper["color_record"](row, coords[epochs[2]][source],
                                                      coords[epochs[3]][source], np) is None:
                continue
            stars.append((source, sectors[0], color, float(row["rMeanPSFMag"])))
        if len(stars) < 60:
            raise ValueError(f"Insufficient common stars: {field}")
        roster = Path("U:/coordinatore-r4-bkl046/BKL046-MARS-ZTF-notti-indipendenti-20261206")
        all_files = json.loads(load(roster / "acquisizione-v3.json",
                        "89d7b856c9d2c24017503382e4aa2102ae81da54da2e4b3d4f5131100e70254a"))["inputs"]
        entries = {item["referenceId"]: item for item in all_files
                   if (item["field"], item["role"]) == (field, "science")}
        color = np.array([s[2] for s in stars])
        mag = np.array([s[3] for s in stars])
        sector = np.array([s[1] for s in stars])
        coordinates, response = {}, {}
        for date in epochs:
            info = entries[date]
            file = roster / "ritagli" / info["path"]
            with file.open("rb") as reader:
                if file_digest(reader, "sha256").hexdigest() != info["sha256"]:
                    raise ValueError("Science image identity differs")
            header = fits.getheader(file)
            wcs = WCS(header).celestial
            ra, dec = zip(*(coords[date][s[0]] for s in stars), strict=True)
            x, y = wcs.world_to_pixel_values(ra, dec)
            normalized = (2 * x / header["NAXIS1"] - 1, 2 * y / header["NAXIS2"] - 1)
            coordinates[date] = np.column_stack((color, mag, *normalized))
            zub, archive = np.array([observations[date][s[0]][:2] for s in stars]).T
            archive = archive + coefficients[date] * color
            response[date] = np.column_stack((archive - mag, zub - mag, zub - archive))
        captures[field] = (epochs, sector, coordinates, response)
    return captures


def scoring(prediction, actual, np):
    residual = actual - prediction
    return dict(p90AbsMmag=float(np.percentile(np.abs(residual), 90) * 1000),
                rmseMmag=float(np.sqrt(np.mean(residual**2)) * 1000))


def fit_fold(date, test_sector, epochs, sectors, coordinates, response, np):
    groups = sorted(d for d in epochs if d != date)
    train = np.ones(len(sectors), dtype=bool) if test_sector is None else sectors != test_sector
    test = np.ones(len(sectors), dtype=bool) if test_sector is None else sectors == test_sector
    training_x = np.vstack([coordinates[d][train] for d in groups])
    training_y = np.vstack([response[d][train] - np.median(response[d][train], axis=0) for d in groups])
    shifted_actual = response[date] - np.median(response[date], axis=0)
    tested = {}
    for label, dimensions in (("colorMagnitude", 2), ("colorMagnitudeAndPosition", 4)):
        x = np.column_stack((np.ones(len(training_x)), training_x[:, :dimensions]))
        tests = np.column_stack((np.ones(len(sectors)), coordinates[date][:, :dimensions]))
        coefficients, _, rank, _ = np.linalg.lstsq(x, training_y, rcond=None)
        if rank != x.shape[1]:
            raise ValueError("Degenerate training design")
        predicted = tests @ coefficients
        predicted -= np.median(predicted, axis=0)
        tested[label] = predicted
    metrics = {}
    for i, size in enumerate(NAMES):
        metrics[size] = dict(zero=scoring(np.zeros(int(test.sum())), shifted_actual[test, i], np),
                            **{k: scoring(v[test, i], shifted_actual[test, i], np) for k, v in tested.items()})
    return dict(heldOutNight=date, heldOutSector=test_sector, trainingRows=len(training_x),
                testStars=int(test.sum()), metrics=metrics)


def summarize(folds):
    modes = ("zero", "colorMagnitude", "colorMagnitudeAndPosition")
    from statistics import median
    return {
        label: dict(
            medianFoldP90Mmag={mode: median(f["metrics"][label][mode]["p90AbsMmag"] for f in folds)
                                for mode in modes},
            spatialWinsOverColor=sum(f["metrics"][label][modes[2]]["p90AbsMmag"] <
                                     f["metrics"][label][modes[1]]["p90AbsMmag"] for f in folds),
            folds=len(folds),
        ) for label in NAMES
    }


def run(root, output):
    helper = controls(root)
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS, FITSFixedWarning
    import warnings
    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    captured = paired_rows(helper, root, np, WCS, fits)
    fields = {}
    for field, (epochs, sector, coordinates, responses) in captured.items():
        eligible = sorted(int(s) for s in set(sector) if int((sector == s).sum()) >= MIN_SECTOR)
        if len(eligible) < 3:
            raise ValueError(f"Insufficient sectors: {field}")
        nights = [fit_fold(day, None, epochs, sector, coordinates, responses, np) for day in epochs]
        crossed = [fit_fold(day, s, epochs, sector, coordinates, responses, np)
                   for day, s in product(epochs, eligible)]
        fields[field] = dict(commonStars=len(sector), eligibleSectors=eligible,
                             heldNight=dict(summary=summarize(nights), folds=nights),
                             heldNightAndSector=dict(summary=summarize(crossed), folds=crossed))
    report = dict(schema="BKL046_ZTF_ZUBERCAL_HELD_OUT_SPATIAL_COLOR_V1", sources=PINS,
                  commonAcrossAllFourNights=True, noAbsoluteZeropointPredicted=True,
                  independentRawPhotonMeasurements=False, fields=fields,
                  nativeExecutions=0, scientificClosures=0)
    raw = (json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if output.exists():
        if output.read_bytes() != raw:
            raise ValueError("Replay differs")
    else:
        with output.open("xb") as writer:
            writer.write(raw)
    print(sha256(raw).hexdigest())


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
