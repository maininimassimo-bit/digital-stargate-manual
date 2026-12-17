"""Separate the two band residuals in the archived ACS 10054 color ratios."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from math import isclose, isfinite
from pathlib import Path
from statistics import mean
from zipfile import ZipFile


PIN = "9ceacc6767182382a5300484ff527d5ab554480c92b52080716acad0169a60d5"


def flux(rows, flagged):
    if len(rows) != 2 or len({row["exposure"] for row in rows}) != 2:
        raise ValueError("Expected two distinct observations")
    values = {}
    for row in rows:
        value = row["fLambda"]
        if not isfinite(value) or value <= 0 or bool(row["fullWellPixels"]) != flagged:
            raise ValueError("Unexpected flux or full-well flag")
        values[row["exposure"]] = value
    return values


def analyze(raw):
    if sha256(raw).hexdigest() != PIN:
        raise ValueError("Unexpected source archive")
    with ZipFile(BytesIO(raw)) as archive:
        first = archive.read("riscontro-1.json")
        if first != archive.read("riscontro-2.json"):
            raise ValueError("Source replays disagree")
    source = json.loads(first)
    spectra = source["bandMeans"]
    cases = []
    seen = set()
    for row in source["summary"]:
        num, den, mode = row["numerator"], row["denominator"], row["mode"]
        sky = tuple(row["sky"])
        key = (num, den, mode, sky)
        if key in seen:
            raise ValueError("Duplicate case")
        seen.add(key)
        x = flux(row["numeratorRows"], num == "F606W")
        y = flux(row["denominatorRows"], False)
        x_mean, y_mean = mean(x.values()), mean(y.values())
        models = {}
        for model, bands in spectra.items():
            xn, yn = bands[num]["meanFlam"], bands[den]["meanFlam"]
            en, ed = x_mean / xn - 1, y_mean / yn - 1
            color = (en - ed) / (1 + ed)
            if not (isclose(x_mean / y_mean, row["observed"], rel_tol=1e-14)
                    and isclose(xn / yn, row["synthetic"][model], rel_tol=1e-14)
                    and isclose(100 * color, row["deviationPct"][model], abs_tol=1e-11)):
                raise ValueError("Color did not reconcile")
            models[model] = {
                "numeratorSignedPercent": 100 * en,
                "denominatorSignedPercent": 100 * ed,
                "colorSignedPercent": 100 * color,
                "numeratorExposureSignedPercent": {name: 100 * (f / xn - 1) for name, f in x.items()},
                "denominatorExposureSignedPercent": {name: 100 * (f / yn - 1) for name, f in y.items()},
            }
        cases.append({"numerator": num, "denominator": den, "mode": mode, "skyPixels": sky, "models": models})
    expected = {(n, "F660N", m, s) for n in ("F606W", "F658N")
                for m in ("retainFullWell", "excludeFullWell") for s in ((35, 48), (42, 55))}
    if seen != expected:
        raise ValueError("Incomplete color cases")
    return {
        "schema": "BKL046_ACS10054_G191B2B_COLOR_RESIDUAL_COMPONENTS_V1",
        "sourceArchiveSha256": PIN, "sourceReportSha256": sha256(first).hexdigest(),
        "cases": cases, "nativeExecutions": 0, "scientificClosures": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = analyze(args.archive.read_bytes())
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
