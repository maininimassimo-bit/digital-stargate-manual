"""Screen a fixed altitude-stratified StarDICE r-band sample and fit its instrumental trend."""

import argparse
from hashlib import sha256
import json
from math import isfinite, log10, radians, sin
from pathlib import Path
import re
from statistics import median
from urllib.request import urlopen

from fotometria import FILE, RADII, npy, screen


ROOT = "https://supernovae.in2p3.fr/stardice/stardiceot1/data_releases/DR0/"
NIGHTS = ("2023_02_14", "2023_09_05", "2023_11_07")
SAMPLE = 16
COLS = ("mountTARGET", "filterwheelfilter", "EXPNUM", "cameraexptime", "MOUNTALT")


def pin(raw):
    return sha256(raw).hexdigest()


def select(summary, exhaustive):
    rows = (row for row in npy(summary, COLS)
            if re.sub(r"[^A-Z0-9]", "", row["mountTARGET"].upper()) == "G191B2B"
            and row["filterwheelfilter"] == "r" and 30 <= row["MOUNTALT"] <= 90)
    ranked = sorted(rows, key=lambda row: (row["MOUNTALT"], row["EXPNUM"]))
    if exhaustive:
        return ranked
    if len(ranked) < SAMPLE:
        raise ValueError("Insufficient altitude coverage for the frozen selection")
    return [ranked[round(k * (len(ranked) - 1) / (SAMPLE - 1))] for k in range(SAMPLE)]


def fetch(path, url):
    with urlopen(url, timeout=20) as response:
        if response.geturl() != url:
            raise ValueError("Unexpected redirect")
        raw = response.read(8 * 1024 * 1024 + 1)
    if len(raw) > 8 * 1024 * 1024:
        raise ValueError("Source exceeds bounded read")
    with path.open("xb") as stream:
        stream.write(raw)
    return raw


def fit(rows, radius):
    values = [(r["airmassApprox"], -2.5 * log10(r["aperture"][radius]["rateADUPerSecond"]), r["rank"])
              for r in rows if not r["reasons"]]
    train = [(x, y) for x, y, rank in values if rank % 2 == 0]
    test = [(x, y) for x, y, rank in values if rank % 2 != 0]
    slopes = [(b[1] - a[1]) / (b[0] - a[0])
              for i, a in enumerate(train) for b in train[i+1:] if abs(b[0] - a[0]) >= 0.02]
    result = {"training": len(train), "validation": len(test)}
    if len(train) < 4 or len(test) < 3 or len(slopes) < 4:
        return {**result, "state": "INSUFFICIENT_SAMPLE"}
    slope = median(slopes)
    intercept = median(y - slope*x for x, y in train)
    plain = median(y for _, y in train)
    return {**result, "state": "INSTRUMENTAL_MODEL",
            "slopeMagnitudePerAirmass": slope,
            "trainingAirmassRange": [min(x for x, _ in train), max(x for x, _ in train)],
            "validationAirmassRange": [min(x for x, _ in test), max(x for x, _ in test)],
            "validationMedianAbsoluteResidualMagnitude": median(abs(y - (intercept + slope*x)) for x, y in test),
            "validationBaselineMedianAbsoluteResidualMagnitude": median(abs(y-plain) for _, y in test)}


def run(summaries, inputs, fetch_sources, exhaustive):
    evidence = {}
    source_list = []
    nights = ("2023_09_05",) if exhaustive else NIGHTS
    for night in nights:
        summary = (summaries / f"{night}.npy").read_bytes()
        directory = inputs / night
        if fetch_sources:
            directory.mkdir()
        index_path = directory / "index.html"
        index = fetch(index_path, f"{ROOT}{night}/") if fetch_sources else index_path.read_bytes()
        names = {name for name in re.findall(r'href="([^"]+)"', index.decode("utf-8")) if re.fullmatch(FILE, name)}
        by_exp = {int(re.fullmatch(FILE, name)[1]): name for name in names}
        rows = []
        for rank, meta in enumerate(select(summary, exhaustive)):
            expnum = int(meta["EXPNUM"])
            name = by_exp.get(expnum)
            row = {"exposure": expnum, "reasons": ["catalogAbsentFromIndex"]}
            if name:
                url = f"{ROOT}{night}/{name}"
                path = directory / name
                raw = fetch(path, url) if fetch_sources else path.read_bytes()
                row = screen(raw, expnum, meta)
                source_list.append({"night": night, "name": name, "url": url, "sha256": pin(raw)})
            altitude = meta["MOUNTALT"]
            if not isfinite(altitude):
                raise ValueError("Nonfinite altitude")
            rows.append({**row, "rank": rank, "altitudeDegrees": altitude,
                         "airmassApprox": 1 / sin(radians(altitude))})
        evidence[night] = {"summarySha256": pin(summary), "indexSha256": pin(index), "sample": rows,
                           "accepted": sum(not row["reasons"] for row in rows),
                           "models": {radius: fit(rows, radius) for radius in RADII}}
    return {"schema": "BKL046_STARDICE_DR0_R_INSTRUMENTAL_REPEATABILITY_V1",
            "selection": "ALL_ABOVE_30_DEGREES" if exhaustive else "ALTITUDE_QUANTILES",
            "sources": source_list, "nights": evidence,
            "absoluteCalibrationQualified": False, "nativeExecutions": 0, "scientificClosures": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ("summaries", "inputs", "output"):
        parser.add_argument(label, type=Path)
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--full-september", action="store_true")
    args = parser.parse_args()
    result = run(args.summaries, args.inputs, args.fetch, args.full_september)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
