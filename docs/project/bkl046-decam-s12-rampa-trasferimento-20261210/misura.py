"""Transfer models between the two held DECam S12 exposure ramps."""

import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / "BKL046-DECam-S12-Ricerca-Livelli-20261210"
DRIVER_SHA = "97ae0fe2ae9a7dc4f587571e60ed3561b2297b69da210f285a495bfe48827888"
BASELINE_SHA = "d3aa3ba12ef1cd79210487aefe015eace97c8a45143d118835b41928ebc6ae0f"
PLAN_SHA = "182b7bbede5e5f98a00c418759d5f92eb03222cfa214b1ebeac2ce1cde841318"
MODELS = {
    "gain": ("gain",),
    "offsetAndGain": ("offset", "gain"),
    "gainAndTime": ("gain", "time"),
    "offsetGainAndTime": ("offset", "gain", "time"),
}


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Fixed data differ: {path.name}")
    return data


def extract(folder, np, fits):
    driver = pinned(PRIOR / "misura.py", DRIVER_SHA).decode("utf-8")
    reference = json.loads(pinned(PRIOR / "riscontro.json", BASELINE_SHA))
    expected = {name for night in reference["nights"].values() for pair in night["durationPairs"]
                if pair["accepted"] for name in pair["records"]}
    if len(expected) != 16:
        raise ValueError("Unexpected frozen accepted roster")
    planes = {}

    def record_medians(amp, name, valid, values):
        if name in expected:
            plane = np.full(valid.shape, np.nan, dtype=np.float64)
            plane[valid] = np.nanmedian(values[valid], axis=(1, 2))
            planes[amp, name] = plane

    edge = "                    level = float(np.median(np.nanmedian(pixels[valid], axis=(1, 2))))"
    if driver.count(edge) != 1:
        raise ValueError("Frozen screening interface differs")
    source = driver.replace(edge, edge + "\n                    record_medians(amp, name, valid, pixels)")
    scope = {"__name__": "frozen_ramp", "__file__": str(PRIOR / "misura.py"),
             "record_medians": record_medians}
    exec(compile(source, "frozen-s12-screen", "exec"), scope)
    selection = PRIOR / "selezione.json"
    if scope["measure"](folder, selection, np, fits) != reference:
        raise ValueError("Frozen measurement did not reproduce")
    rows = [row for row in reference["readouts"] if row["archiveMd5"] in expected]
    time_by_id = {row["md5sum"]: datetime.fromisoformat(row["dateobs_center"])
                  for row in json.loads(selection.read_bytes())["records"]}
    if set(planes) != {(amp, name) for amp in ("A", "B") for name in expected}:
        raise ValueError("Unexpected measurement roster")
    return rows, time_by_id, planes


def evaluate(folder, np, fits):
    pinned(ROOT / "PROTOCOLLO.md", PLAN_SHA)
    rows, time_by_id, planes = extract(folder, np, fits)
    labels = sorted({row["night"] for row in rows})
    night = np.array([row["night"] for row in rows])
    if len(labels) != 2 or any(np.count_nonzero(night == label) != 8 for label in labels):
        raise ValueError("Days or frame count differs")
    ids = [row["archiveMd5"] for row in rows]
    elapsed = np.zeros(len(rows), dtype=np.float64)
    spans = {}
    for label in labels:
        mask = night == label
        stamps = [time_by_id[name].timestamp() for name, selected in zip(ids, mask, strict=True) if selected]
        span = float(np.ptp(stamps))
        if span <= 0:
            raise ValueError("Time coordinates are degenerate")
        elapsed[mask] = (stamps - np.mean(stamps)) / span
        spans[label] = span

    results = {}
    for amp in ("A", "B"):
        levels = np.array([row["amplifiers"][amp]["measuredAdu"] for row in rows])
        blocks = np.stack([planes[amp, name] for name in ids])
        common = np.isfinite(blocks).all(axis=0)
        coverage = float(common.sum() / 10752)
        if not 0.8 <= coverage <= 1:
            raise ValueError("Insufficient common coverage")
        response = blocks[:, common] - levels[:, None]
        fits_by_night = {}
        predictions = []
        for label in labels:
            train = night == label
            test = ~train
            columns = {"offset": np.ones(len(rows)), "gain": levels / levels[train].mean(),
                       "time": elapsed}
            metric = {"constant": np.quantile(np.abs(response[test]) / levels[test, None], 0.95, axis=1)}
            conditions = {}
            coefficients = {}
            for name, terms in MODELS.items():
                matrix = np.column_stack([columns[term] for term in terms])
                estimate, _, rank, singular = np.linalg.lstsq(matrix[train], response[train], rcond=None)
                if rank != len(terms):
                    raise ValueError(f"Rank deficient for {name} on {label}")
                conditions[name] = float(singular[0] / singular[-1])
                delta = matrix[test] @ estimate - response[test]
                metric[name] = np.quantile(np.abs(delta) / levels[test, None], 0.95, axis=1)
                if "offset" in terms:
                    coefficients[name] = estimate[terms.index("offset")]
            fits_by_night[label] = coefficients
            predictions.append({"trainedOn": label, "testedOn": next(day for day in labels if day != label),
                                "testedArchiveIds": [name for name, op in zip(ids, test, strict=True) if op],
                                "levelTimePearsonR": float(np.corrcoef(levels[train], elapsed[train])[0, 1]),
                                "conditioning": conditions,
                                "p95AbsoluteFractionByExposure": {key: values.tolist()
                                                                  for key, values in metric.items()}})

        def rms(values):
            return float(np.sqrt(np.mean(values ** 2)))

        shifts = {label: rms(values["offsetAndGain"] - values["offsetGainAndTime"])
                  for label, values in fits_by_night.items()}
        across = {model: rms(fits_by_night[labels[0]][model] - fits_by_night[labels[1]][model])
                  for model in ("offsetAndGain", "offsetGainAndTime")}
        results[amp] = {"centralBlocks": int(common.sum()), "commonCoverage": coverage,
                        "transfer": predictions, "offsetShiftWithTimeTermRmsAdu": shifts,
                        "offsetChangeBetweenNightsRmsAdu": across}
    return {"schema": "BKL046_S12_RAMP_CROSS_NIGHT_TRANSFER_V1", "protocolSha256": PLAN_SHA,
            "screeningReportSha256": BASELINE_SHA, "screeningReproduced": True, "frames": len(rows),
            "spanSeconds": spans, "results": results, "nativeExecutions": 0, "scientificClosure": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    import numpy as np
    from astropy.io import fits
    report = evaluate(args.data, np, fits)
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
