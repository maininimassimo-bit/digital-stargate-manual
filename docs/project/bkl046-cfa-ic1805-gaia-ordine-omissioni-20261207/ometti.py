"""Exhaustively omit up to two matched stars from the IC 1805 comparison."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

INPUT = "45f7fb481cf00e2bfa01f0890319220f1027d5359eed409d0339a6a3af4930bd"
GEOMETRIES = ("nominal", "sourceHistory", "otherCells")
METHODS = ("directCfa", "debayerFirst")
CHANNELS = ("R", "G", "B")
CALIBRATIONS = ("A", "B")


def p90(values):
    ordered = sorted(values)
    i, r = divmod(9 * (len(ordered) - 1), 10)
    return ordered[i] if not r else ordered[i] + r/10 * (ordered[i+1] - ordered[i])


def signs(values):
    return dict(cfaBetter=sum(v > 1e-12 for v in values),
                debayerBetter=sum(v < -1e-12 for v in values),
                tie=sum(abs(v) <= 1e-12 for v in values))


def repeats(row, cal, ch, geo, method):
    a, b = row["results"][cal][ch]["flux"][geo][method]
    if min(a, b) <= 0:
        raise ValueError("Invalid measured flux")
    return 200 * abs(a-b) / (a+b)


def calculate(report):
    rows = {r["ordinal"]: r for r in report["rows"]}
    parent = {(r["calibration"], r["channel"]): r for r in report["summaries"]}
    if len(rows) != len(report["rows"]) or len(rows) != 32 or len(parent) != 6:
        raise ValueError("Unexpected report roster")
    channel_stars = {}
    endpoints = {}
    for channel in CHANNELS:
        sets = [{key for key, row in rows.items() if row["results"][cal][channel]["state"] == "MEASURED"}
                for cal in CALIBRATIONS]
        channel_stars[channel] = sets[0] & sets[1]
        for cal, stars in zip(CALIBRATIONS, sets, strict=True):
            original = parent[cal, channel]
            if len(stars) != original["statuses"]["MEASURED"]:
                raise ValueError("Original channel support")
            for geo in GEOMETRIES:
                for method in METHODS:
                    key = (cal, channel, geo, method)
                    endpoints[key] = {sid: repeats(rows[sid], *key) for sid in stars}
                    if abs(p90(endpoints[key].values()) -
                           original["outcomes"][geo][method]["repeatabilityP90Pct"]) > 1e-12:
                        raise ValueError("Original P90 changed")
    common = set.intersection(*channel_stars.values())
    if [len(channel_stars[c]) for c in CHANNELS] != [8, 11, 8]:
        raise ValueError("Changed paired support")

    support_results = {}
    common_omissions = {}
    for support_name, in_support in (("perChannel", channel_stars),
                                     ("allColors", dict.fromkeys(CHANNELS, common))):
        output = []
        for ch, stars in in_support.items():
            ordered = sorted(stars)
            configs = [(cal, geo) for cal in CALIBRATIONS for geo in GEOMETRIES]
            by_config = {key: {} for key in configs}
            joint = {}
            for drops in (0, 1, 2):
                agreement = []
                paths = {key: [] for key in configs}
                for omitted in combinations(ordered, drops):
                    retained = stars - set(omitted)
                    deltas = []
                    for cal, geo in configs:
                        direct, early = (endpoints[cal, ch, geo, method] for method in METHODS)
                        delta = p90(early[k] for k in retained) - p90(direct[k] for k in retained)
                        paths[cal, geo].append(delta)
                        deltas.append(delta)
                    s = signs(deltas)
                    verdict = ("allCfa" if s["cfaBetter"] == len(configs) else
                               "allDebayer" if s["debayerBetter"] == len(configs) else "mixedOrTie")
                    agreement.append(verdict)
                    if support_name == "allColors":
                        common_omissions.setdefault(omitted, {})[ch] = verdict
                joint[str(drops)] = {label: agreement.count(label) for label in ("allCfa", "allDebayer", "mixedOrTie")}
                for config, deltas in paths.items():
                    by_config[config][str(drops)] = dict(observations=len(deltas),
                        minDifferencePp=min(deltas), maxDifferencePp=max(deltas), **signs(deltas))
            cells = []
            for cal, geo in configs:
                direct, early = (endpoints[cal, ch, geo, method] for method in METHODS)
                cells.append(dict(calibration=cal, geometry=geo, omissions=by_config[cal, geo],
                                  singleStarAgreement=signs([early[k] - direct[k] for k in stars])))
            output.append(dict(channel=ch, stars=len(stars), joint=joint, configurations=cells))
        support_results[support_name] = output
    common_green_blue = {}
    for drops in (0, 1, 2):
        rosters = [r for k, r in common_omissions.items() if len(k) == drops]
        common_green_blue[str(drops)] = dict(observations=len(rosters),
            greenCfaAndBlueDebayer=sum(r["G"] == "allCfa" and r["B"] == "allDebayer" for r in rosters))
    return dict(commonGreenBlue=common_green_blue, schema="BKL046_IC1805_GAIA_CFA_PAIRED_OMISSION_V1",
                sourceSha256=INPUT, sourceP90Reproduced=True, commonRgbStars=len(common),
                results=support_results, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    raw = Path(sys.argv[1]).read_bytes()
    if sha256(raw).hexdigest() != INPUT:
        raise ValueError("Source pin")
    print(json.dumps(calculate(json.loads(raw)), indent=2, sort_keys=True, allow_nan=False))
