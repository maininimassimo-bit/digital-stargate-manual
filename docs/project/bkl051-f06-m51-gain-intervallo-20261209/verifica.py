"""Screen the historical M51 flat series for photon-transfer signal coverage."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import numpy as np


ROOT = Path(__file__).resolve().parent
BIAS = ROOT.parent / "BKL051-F06-M51-Bias-QHY695A-20261209"
PINS = {
    ROOT / "PROTOCOLLO.md": "1cefc3acaa71572fc50c05b4bcead0f3937b346e07a6f86e68bcc22b7d109c9f",
    BIAS / "verifica.py": "27aaf1b8ebce6bedad3b6dc7f40f9cd2cd68c209a3811dd541f3eb33f9622814",
    BIAS / "riscontro.json": "534f6b3d60889c2b94c4f996603c156cd6fb8c47384c20c5d4e9785fc6d76f8a",
}
FLAT_PATH = Path("G:/DigitalStarGate/BKL051/work/camera-workbook-provenance-20261023-r1/"
                 "flat-candidate-readonly-copy-r1/sources")
CENTRAL = "centralHalfEachAxis"


def regions(image):
    h, w = image.shape
    return {"full": image, CENTRAL: image[h//4:3*h//4, w//4:3*w//4]}


def measure(group, load):
    results = []
    seen = set()
    for pair in group["pairs"]:
        refs = pair["inputRefs"]
        if seen.intersection(refs):
            raise ValueError("Repeated input in series")
        seen.update(refs)
        images = [load(ref, pin) for ref, pin in zip(refs, pair["sourceSha256"], strict=True)]
        endpoints = [[int((image == value).sum()) for value in (0, 65535)] for image in images]
        a, b = map(regions, images)
        measurements = {}
        for label in a:
            left, right = a[label], b[label]
            measurements[label] = {"rawMean": float((left.mean()+right.mean())/2),
                                   "variance": float(np.subtract(left, right, dtype=np.int32).var(ddof=1)/2)}
        results.append({"pairRef": pair["pairRef"], "endpointCounts": endpoints,
                        "includedInFit": not any(any(counts) for counts in endpoints), "regions": measurements})
    if len(seen) != 10 or seen != set(group["allInputRefs"]) or len(results) != 5:
        raise ValueError("Frozen cohort differs")
    return results


def fit(signal, variance, bias_variance):
    center = signal.mean()
    design = np.column_stack((signal-center, np.ones_like(signal)))
    free, _, rank, _ = np.linalg.lstsq(design, variance, rcond=None)
    if rank != 2 or (signal <= 0).any():
        raise ValueError("Cannot fit photon-transfer observations")
    fixed = float(signal @ (variance-bias_variance)/(signal @ signal))
    return {
        "freeSlopeAduPerElectron": float(free[0]),
        "freeInterceptAduSquared": float(free[1] - free[0]*center),
        "fixedHistoricalBiasSlopeAduPerElectron": fixed,
        "freeRelativeRms": float(np.sqrt(np.mean(((design @ free-variance)/variance)**2))),
        "fixedRelativeRms": float(np.sqrt(np.mean(((bias_variance+fixed*signal-variance)/variance)**2))),
    }


def fits_by_region(series, pedestal, bias_variance):
    out = {}
    for region, origin in pedestal.items():
        rows = {}
        for label, entries in series.items():
            good = [item["regions"][region] for item in entries["pairs"] if item["includedInFit"]]
            if not good:
                raise ValueError(f"No included observations from {label}")
            signal = np.array([item["rawMean"]-origin for item in good])
            variance = np.array([item["variance"] for item in good])
            rows[label] = {"netSignalAduMinMedianMax": np.quantile(signal, [0, 0.5, 1]).tolist(),
                           "varianceMedian": float(np.median(variance)), "pairsIncluded": len(good)}
        x = np.array([row["netSignalAduMinMedianMax"][1] for row in rows.values()])
        y = np.array([row["varianceMedian"] for row in rows.values()])
        selected = np.arange(len(rows))
        out[region] = {
            "biasPedestalAdu": origin, "historicalBiasVarianceAduSquared": bias_variance[region],
            "series": rows, "netSignalMedianSpanPercent": float(100*np.ptp(x)/np.median(x)),
            "all": fit(x, y, bias_variance[region]),
            "leaveOneFilterOut": {label: fit(x[selected != i], y[selected != i], bias_variance[region])
                                  for i, label in enumerate(rows)},
        }
    return out


def main(output, material_root, bias_root, flat_root):
    for path, digest in PINS.items():
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Pinned evidence differs: {path.name}")
    prior = runpy.run_path(str(BIAS / "verifica.py"))
    oracle_path = prior["ORACLE"] / "verifica.py"
    if sha256(oracle_path.read_bytes()).hexdigest() != prior["ORACLE_SOURCE"]:
        raise ValueError("Pinned decoder differs")
    oracle = runpy.run_path(str(oracle_path))
    pinned, decode = (oracle[name] for name in ("pinned", "decode"))
    report0 = json.loads(pinned(prior["ORACLE"] / "riscontro.json", prior["ORACLE_REPORT"]))
    design, envelope = (json.loads(pinned(material_root / "material" / name, report0["sourcePins"][name]))
                        for name in ("calibration-pair-design.json", "calibration-envelope.json"))
    groups = {row["groupRef"]: row for row in design["groups"]}
    headers = {row["inputRef"]: row for row in envelope["rows"]}
    bias = groups["CAL-SERIES-00"]
    expected_flat_groups = tuple(f"CAL-SERIES-{i:02}" for i in range(1, 6))
    settings = set()

    def load(ref, pin):
        record = headers[ref]
        source = Path(record["pin"]["path"])
        metadata = record["envelope"]
        historical_bias = metadata["frameKind"] == "BIAS"
        origin = prior["HISTORICAL_FOLDER"] if historical_bias else FLAT_PATH
        folder = bias_root if historical_bias else flat_root
        if source.parent != origin or record["pin"]["sha256"] != pin:
            raise ValueError("Archived source binding differs")
        raw = pinned(folder / source.name, pin)
        if len(raw) != record["pin"]["byteLength"]:
            raise ValueError("Source length differs")
        settings.add(prior["frame_settings"](raw, metadata))
        if historical_bias:
            return prior["decode_bias"](raw, metadata)
        if (metadata["frameKind"] != "FLAT"
                or metadata["properties"]["Observation:Object:Name"]["value"] != "Flat_M51"):
            raise ValueError("Unapproved flat cohort")
        return decode(raw, metadata)

    bias_regions = {label: [] for label in ("full", CENTRAL)}
    for pair in bias["pairs"]:
        images = [load(ref, pin) for ref, pin in zip(pair["inputRefs"], pair["sourceSha256"], strict=True)]
        a, b = map(regions, images)
        for label in bias_regions:
            bias_regions[label].append(((a[label].mean()+b[label].mean())/2,
                                        np.subtract(a[label], b[label], dtype=np.int32).var(ddof=1)/2))
    pedestal, bias_variance = (dict(zip(bias_regions, [float(np.median(np.asarray(values)[:, index]))
                                                   for values in bias_regions.values()]))
                               for index in (0, 1))
    source = json.loads((BIAS / "riscontro.json").read_bytes())
    if not np.isclose(bias_variance["full"], source["rmsAduMinMedianMax"]["bias"][1]**2, rtol=1e-12):
        raise ValueError("Independent bias median differs")
    series = {}
    for label in expected_flat_groups:
        group = groups[label]
        if group["frameKind"] != "FLAT" or group["acquisitionDate"] != "2026-03-22":
            raise ValueError("Frozen March flat cohorts differ")
        series[group["filter"]] = {"groupRef": label, "exposureSeconds": group["exposureSeconds"], "pairs": measure(group, load)}
    if len(settings) != 1 or len(series) != 5:
        raise ValueError("Sensor settings or filter cohort differs")
    report = {"series": series, "fits": fits_by_region(series, pedestal, bias_variance),
              "settingsMatched": True, "flatFilesVerified": 50, "biasFilesVerified": 10,
              "protocolSha256": PINS[ROOT / "PROTOCOLLO.md"], "biasReportSha256": PINS[BIAS / "riscontro.json"],
              "gainCalibrated": False, "scientificAcceptance": False, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
