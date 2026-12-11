"""Exhaustive paired omissions for the M8-M20 aperture-center comparison."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys

INPUT = "6bfd4cdca58624d16e070dcc0b34ec3e8c18c63ecc13ab9b1fa9c0133501501f"
HELPER = "d75a1aa5d2c7c79e22d0c551d0bf64aed2396527fb85da854f4a406800b2aa98"
GEOMETRIES = ("mosaic", "binnedFixedCenter", "binnedRecentered")
METHODS = ("directCfa", "debayerFirst")
CHANNELS = ("R", "G", "B")
CALIBRATIONS = ("A", "B")


def pinned(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin mismatch: {path.name}")
    return value


def consensus(rows, signs):
    counts = signs(rows)
    return ("allCfa" if counts["cfaBetter"] == len(rows) else
            "allDebayer" if counts["debayerBetter"] == len(rows) else "mixedOrTie")


def calculate(report, helpers):
    p90, repeats, signs = (helpers[k] for k in ("p90", "repeats", "signs"))
    rows = {r["star"]: r for r in report["rows"]}
    parent = {(r["calibration"], r["channel"]): r for r in report["summaries"]}
    if len(rows) != len(report["rows"]) or len(rows) != 53 or len(parent) != 6:
        raise ValueError("Unexpected roster")
    endpoints = {}
    per_channel = {}
    for channel in CHANNELS:
        sets = [{k for k, row in rows.items() if row["results"][cal][channel]["state"] == "MEASURED"}
                for cal in CALIBRATIONS]
        per_channel[channel] = sets[0] & sets[1]
        for cal, stars in zip(CALIBRATIONS, sets, strict=True):
            original = parent[cal, channel]
            if len(stars) != original["statuses"]["MEASURED"]:
                raise ValueError("Original support")
            for geo in GEOMETRIES:
                for method in METHODS:
                    key = (cal, channel, geo, method)
                    endpoints[key] = {star: repeats(rows[star], *key) for star in stars}
                    if abs(p90(endpoints[key].values()) -
                           original["outcomes"][geo][method]["repeatabilityP90Pct"]) > 1e-12:
                        raise ValueError("Original P90 changed")
    if [len(per_channel[c]) for c in CHANNELS] != [38, 53, 38]:
        raise ValueError("Changed matched cohort")

    common = set.intersection(*per_channel.values())
    results = {}
    for name, support in (("perChannel", per_channel), ("commonRgb", dict.fromkeys(CHANNELS, common))):
        output = []
        for ch, stars in support.items():
            ordered = sorted(stars)
            configs = [(cal, geo) for geo in GEOMETRIES for cal in CALIBRATIONS]
            summary = {}
            for drops in (0, 1, 2):
                counts = dict(observations=0, allCfa=0, allDebayer=0, mixedOrTie=0,
                              bothCalibrationsSwitchWithCenter=0, switchAndMosaicDebayer=0)
                outcomes = {key: [] for key in configs}
                for omitted in combinations(ordered, drops):
                    retained = stars - set(omitted)
                    deltas = []
                    for cal, geo in configs:
                        direct, early = (endpoints[cal, ch, geo, method] for method in METHODS)
                        dif = p90(early[k] for k in retained) - p90(direct[k] for k in retained)
                        outcomes[cal, geo].append(dif)
                        deltas.append(dif)
                    counts["observations"] += 1
                    counts[consensus(deltas, signs)] += 1
                    center_switch = (consensus(deltas[2:4], signs) == "allCfa"
                                     and consensus(deltas[4:6], signs) == "allDebayer")
                    counts["bothCalibrationsSwitchWithCenter"] += center_switch
                    counts["switchAndMosaicDebayer"] += center_switch and consensus(deltas[:2], signs) == "allDebayer"
                details = [dict(calibration=cal, geometry=geo, minimumPp=min(series), maximumPp=max(series),
                                **signs(series)) for (cal, geo), series in outcomes.items()]
                summary[str(drops)] = dict(joint=counts, details=details)
            output.append(dict(channel=ch, stars=len(stars), omissions=summary))
        results[name] = output
    return dict(schema="BKL046_M8M20_CFA_CENTER_SWITCH_PAIRED_OMISSION_V1",
                replayedInputP90=True, commonRgbStars=len(common), results=results,
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    data, helper = map(Path, sys.argv[1:])
    pinned(helper, HELPER)
    operations = runpy.run_path(str(helper))
    print(json.dumps(calculate(json.loads(pinned(data, INPUT)), operations),
                     indent=2, sort_keys=True, allow_nan=False))
