"""Reconcile the NGSL comparison with the Hipparcos variability summary."""
import argparse
import csv
from hashlib import sha256
import io
import json
from math import isfinite, log10
from pathlib import Path
from statistics import median
from urllib.parse import urlencode
from urllib.request import urlopen

PINS = {
    "comparison": "34776fa36a9c408a4ec4f6d583e4bbe1de4bbe8ec93a25449dcb0a6d723380aa",
    "cohort": "8a19aa293f5e39a5defec52971ac957355c2b9eeed13194c5e7bcdca02c92150",
}
COLUMNS = ["HIP", "Hpmag", "Hpscat", "o_Hpmag", "Hpmax", "HPmin", "Period", "HvarType"]
BASE = "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?"


def pinned(path, key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != PINS[key]:
        raise ValueError(f"Pin differs: {key}")
    return json.loads(raw)


def hipparcos(root, hip, acquire):
    leaf = f"hip-{hip}.tsv"
    file = root / leaf
    url = BASE + urlencode({"-source": "I/239/hip_main", "-out": ",".join(COLUMNS), "HIP": hip, "-out.max": 2})
    new = acquire and not file.exists()
    if new:
        with urlopen(url, timeout=12) as response:
            data = response.read(64_001)
    else:
        data = file.read_bytes()
    if len(data) > 64_000 or b"#Name: I/239/hip_main" not in data:
        raise ValueError(f"Unexpected table for HIP {hip}")
    lines = [line for line in data.decode("utf-8").splitlines() if line.strip() and not line.startswith("#")]
    records = list(csv.reader(io.StringIO("\n".join(lines)), delimiter="\t"))
    if (len(records) != 4 or records[0] != COLUMNS
            or len(records[3]) != len(COLUMNS) or records[3][0].strip() != str(hip)):
        raise ValueError(f"Unexpected response for HIP {hip}")
    if new:
        with file.open("xb") as stream:
            stream.write(data)
        if file.read_bytes() != data:
            raise ValueError("Readback mismatch")
    values = dict(zip(COLUMNS[1:], (x.strip() or None for x in records[3][1:]), strict=True))
    for k in ("Hpmag", "Hpscat", "Hpmax", "HPmin", "Period"):
        if values[k] is not None:
            values[k] = float(values[k])
            if not isfinite(values[k]):
                raise ValueError(f"Nonfinite {k}")
    if values["o_Hpmag"] is not None:
        values["o_Hpmag"] = int(values["o_Hpmag"])
    return {"file": leaf, "url": url, "sha256": sha256(data).hexdigest(), "values": values}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--acquire", action="store_true")
    parser.add_argument("--comparison", type=Path)
    parser.add_argument("--cohort", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    data = pinned(args.comparison or root.parent/"BKL046-GaiaXP-NGSL-acquisizione-v575"/"riscontro-confronto-ngsl.json", "comparison")
    refs = pinned(args.cohort or root.parent/"BKL046-GaiaXP-coorte-NGSL-v573"/"riscontro.json", "cohort")
    cohort = {r["gaiaEdr3SourceId"]: r for r in refs["selected"]}
    if len(data["targets"]) != 9 or len({r["sourceId"] for r in data["targets"]}) != 9:
        raise ValueError("Wrong number of targets")

    rows = []
    for r in data["targets"]:
        match = cohort[r["sourceId"]]
        if match["target"] != r["target"]:
            raise ValueError("Target mapping differs")
        hip = hipparcos(root, match["hip"], args.acquire)
        v = hip["values"]
        width = None if v["Hpmax"] is None or v["HPmin"] is None else v["HPmin"]-v["Hpmax"]
        if width is not None and width < 0:
            raise ValueError("Inverted magnitude percentiles")
        ratios = [1+b["gaiaRelativeToNgsl"] for b in r["bins"]]
        if len(ratios) != 6 or min(ratios) <= 0 or not all(isfinite(x) for x in ratios):
            raise ValueError("Invalid flux ratio")
        offsets = [-2.5*log10(ratio) for ratio in ratios]
        grey = median(offsets)
        shape = [10**(-0.4*(m-grey))-1 for m in offsets]
        rows.append({"target": r["target"], "sourceId": r["sourceId"], "hip": match["hip"],
                     "hstObservationDate": match["hubbleObservationDate"], "hstOffsetPixels": match["offsetPixels"],
                     "hipparcos": hip, "hipparcos5to95MagnitudeWidth": width,
                     "bandNm": [b["bandNm"] for b in r["bins"]],
                     "gaiaMinusHstMagnitudeByBand": offsets, "greyMedianMagnitudeOffset": grey,
                     "residualFractionAfterGreyOffset": shape, "maximumAbsoluteResidualFraction": max(map(abs,shape))})
    report = {"schema": "BKL046-NGSL-variability-audit-v1", "pins": PINS,
              "historicHipparcosIsNotContemporaneous": True, "equalPassbands": False,
              "greyOffsetIsDiagnosticOnly": True, "causalAttributionEstablished": False,
              "nativeCalls": 0, "scientificClosures": 0, "targets": rows}
    encoded = (json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    file = root/"riscontro.json"
    if not file.exists():
        with file.open("xb") as stream:
            stream.write(encoded)
    if file.read_bytes() != encoded:
        raise ValueError("Result is not reproducible")
    print(json.dumps({"sha256": sha256(encoded).hexdigest(),
                      "targets": [{"target": r["target"], "HpClass": r["hipparcos"]["values"]["HvarType"],
                                   "HpWidth": r["hipparcos5to95MagnitudeWidth"], "grey": r["greyMedianMagnitudeOffset"],
                                   "shape": r["maximumAbsoluteResidualFraction"]} for r in rows]}))


if __name__ == "__main__":
    main()
