"""Predict a held flat-tile pedestal from disjoint detector tiles."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

PLAN_SHA = "3612f5a5e693c9ecb12e65899bfa66870ef1041d54a6a2e113773f6aadad07ec"
PREVIOUS_DRIVER_SHA = "3d5ca58f82161fda1d924fe1db00fd873bcb112e813185cd3497263c6c4438dd"
PREVIOUS_REPORT_SHA = "4f47396c61ec23e5ed0b9ff566d53c8482cf9ac6a1871c4ecab7fe9088e76e43"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return raw


def main(runtime, archives, calibration, out):
    root = Path(__file__).parent
    plan = json.loads(checked(root / "protocollo.json", PLAN_SHA).decode("utf-8-sig"))
    previous = root.parent / "BKL046-ASI2600MC-Rumore-Flat-Assoluto-20261208"
    source = checked(previous / "verifica.py", PREVIOUS_DRIVER_SHA).decode()
    checked(root.parent / "BKL046-ASI2600MC-Rumore-Coppie-Escluse-20261207" / "verifica.py",
            plan["historicalDriverSha256"])
    needle = "        samples[key] = (scalar, sums, empirical, shared, diagonal)"
    if source.count(needle) != 1:
        raise ValueError("BASE_CONTRACT")
    arrays = {}

    def record(key, scalar, sums, shared):
        if key[0] == "flat":
            assert key not in arrays
            arrays[key] = (scalar, sums, shared)

    with TemporaryDirectory(prefix="ASI2600-tile-test-") as directory:
        framework = {"__name__": "pedestal_replay", "__file__": str(previous / "verifica.py"), "record": record}
        exec(compile(source.replace(needle, needle + "\n        record(key, scalar, sums, shared)"),
                     str(previous / "verifica.py"), "exec"), framework)
        temp = Path(directory) / "replica"
        framework["main"](runtime, archives, calibration, temp)
        checked(temp / "riscontro.json", PREVIOUS_REPORT_SHA)
        checked(temp / "tutti-gli-esiti.json.gz", plan["flatCasesSha256"])

    import numpy as np
    # The replay enforces the historical calibration receipt and geometry pins.
    centers = np.array(json.loads((calibration / "riscontro.json").read_bytes())["tiles"], dtype=float)
    assert centers.shape == (9, 2) and len({tuple(row) for row in centers}) == 9
    normalized = (centers - centers.mean(axis=0)) / centers.std(axis=0)
    design = np.column_stack((np.ones(len(centers)), normalized))
    rows = []
    for (_, tile, band, phase), (scalars, sums, shared) in arrays.items():
        training_tiles = np.arange(len(centers)) != tile
        all_tiles = np.array([arrays["flat", i, band, phase][1].mean(axis=1) for i in range(len(centers))])
        for pair, held in enumerate(sums):
            training_pairs = np.arange(len(sums)) != pair
            variance = float(scalars[training_pairs].mean() * shared)
            assert variance > 0
            train = all_tiles[training_tiles, pair]
            coefficient, _, rank, _ = np.linalg.lstsq(design[training_tiles], train, rcond=None)
            assert rank == 3 and not training_tiles[tile] and not training_pairs[pair]
            predicted = dict(zero=0.0, sameTileOtherPairs=float(np.median(all_tiles[tile, training_pairs])),
                             medianOtherTiles=float(np.median(train)), planarOtherTiles=float(design[tile] @ coefficient))
            modes = {}
            for model, location in predicted.items():
                scores = (held - location) / np.sqrt(variance)
                modes[model] = dict(predictedLocation=location, meanZ=float(scores.mean()),
                                    exceedances=int(np.sum(abs(scores) > 1.959963984540054)))
            rows.append(dict(tile=tile, phase=phase, band=band, pair=pair, samples=len(held), modes=modes))
    assert len(rows) == 1260

    summary = {}
    for phase in range(5):
        phase_rows = [row for row in rows if row["phase"] == phase]
        results = {}
        for mode in plan["models"]:
            whole = []
            for pair in range(7):
                group = [row for row in phase_rows if row["pair"] == pair]
                whole.append(sum(row["modes"][mode]["exceedances"] for row in group) /
                             sum(row["samples"] for row in group))
            results[mode] = dict(wholePairFractions=whole, exceedanceFraction=float(np.mean(whole)),
                                 medianAbsoluteMeanZ=float(np.median([abs(row["modes"][mode]["meanZ"]) for row in phase_rows])))
        summary[str(phase)] = results
    report = dict(schema="BKL046_ASI2600MC_HELD_TILE_LOCATION_V1", protocolSha256=PLAN_SHA,
                  previousFlatReportReplayedExactly=True, wholePairs=7, samplesAcrossAllPhasesComparableOnly=True,
                  rows=rows, summary=summary, calibratedCoverageAccepted=False,
                  doseLinearityQualified=False, scientificClosures=0, nativeExecutions=0)
    with out.open("x", encoding="utf-8", newline="\n") as result:
        json.dump(report, result, sort_keys=True, indent=2, allow_nan=False)
        result.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))