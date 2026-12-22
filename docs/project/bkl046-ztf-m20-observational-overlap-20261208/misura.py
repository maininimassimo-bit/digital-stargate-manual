import hashlib
import json
from pathlib import Path
from statistics import median
import sys


def require(condition, label):
    if not condition:
        raise ValueError(label)


def maximum_match(lunar, control, scales, cap):
    def search(index, used, chosen, cost):
        if index == len(lunar):
            return (-len(chosen), cost, tuple(chosen))
        best = search(index + 1, used, chosen, cost)
        for key in control:
            if key in used:
                continue
            trial = lunar[index]
            d = tuple((trial.features[k] - key.features[k]) / scale for k, scale in scales.items())
            if cap is None or all(abs(x) <= cap for x in d):
                alternative = search(index + 1, used | {key}, [*chosen, (trial.ident, key.ident)],
                                     cost + sum(x * x for x in d))
                best = min(best, alternative)
        return best
    return search(0, set(), [], 0.0)[2]


class Pair:
    def __init__(self, ident, features):
        self.ident = ident
        self.features = features


def main(root, output):
    protocol_raw = (root / "protocollo.json").read_bytes()
    protocol = json.loads(protocol_raw)
    source = {}
    for key, (_, expected) in protocol["sources"].items():
        raw = (root / "fonti" / f"{key}.json").read_bytes()
        require(hashlib.sha256(raw).hexdigest() == expected.lower(), key)
        source[key] = json.loads(raw)
    plan = source["plan"]
    roster = [("lunar", p["dark"], p["bright"]) for p in plan["lunar"]]
    roster += [("control", p["earlier"], p["later"]) for p in plan["controls"]]
    keys = [(a["ref"], b["ref"]) for _, a, b in roster]
    observed = {}
    for name in ("intensity", "robust", "covariance"):
        rows = source[name]["pairs"]
        observed[name] = {(r["baseline"], r["comparison"]): r for r in rows}
        require(len(rows) == len(set(keys)) == 28 and set(observed[name]) == set(keys), name)
    features, groups, years, outcomes = {}, {}, {}, {}
    for (group, a, b), key in zip(roster, keys, strict=True):
        i, r, c = (observed[k][key] for k in ("intensity", "robust", "covariance"))
        year = int(a["night"][:4])
        require(year == int(b["night"][:4]) and
                all(x["year"] == year and x["group"] == group for x in (i, r, c)), "roster")
        s0, s1 = c["seeing"]
        require(r["matched"]["1"]["nCommon"] == r["matched"]["2"]["nCommon"] == c["nCommon"],
                "common sample")
        features[key] = {
            "deltaSeeing": s1 - s0, "deltaAirmass": b["air"] - a["air"],
            "deltaMagZp": c["deltaZeroPointMagnitude"], "meanSeeing": (s0 + s1) / 2,
            "meanAirmass": (a["air"] + b["air"]) / 2, "epochDays": (a["jd"] + b["jd"]) / 2,
        }
        groups[key], years[key] = group, year
        z = c["diagnostics"]["primary"]["stepTwoMinusOne"]["0"]
        outcomes[key] = {
            "localIntensityDn": i["comparisonMinusBaselineDn"],
            "robustNoiseDn2": r["scaleDifferenceDn2"],
            "rawNoiseDn2": z["rawVarianceDifference"],
            "correctedNoiseDn2": z["residualVarianceDifference"],
        }

    all_years = sorted(set(years.values()))
    scales = protocol["features"]
    matches = {}
    for name, cap in [("strict", protocol["caliperMultipliers"][0]), ("wide", protocol["caliperMultipliers"][1]),
                      ("sameYearOnly", None)]:
        rows, roster_by_year = [], {}
        for year in all_years:
            sets = {group: [Pair(k, features[k]) for k in sorted(keys)
                            if years[k] == year and groups[k] == group] for group in ("lunar", "control")}
            selected = maximum_match(sets["lunar"], sets["control"], scales, cap)
            require(len({x for p in selected for x in p}) == 2 * len(selected), "match reuse")
            roster_by_year[year] = dict(lunar=len(sets["lunar"]), control=len(sets["control"]),
                                       matches=len(selected))
            for lunar, control in selected:
                gaps = {k: features[lunar][k] - features[control][k] for k in scales}
                require(cap is None or all(abs(gaps[k]) <= cap * scales[k] for k in scales),
                        "caliper")
                rows.append(dict(year=year, lunar=lunar, control=control, gaps=gaps,
                                 outcomeDifference={k: outcomes[lunar][k] - outcomes[control][k]
                                                    for k in outcomes[lunar]}))
        summary = {k: {"median": median(row["outcomeDifference"][k] for row in rows),
                       "positive": sum(row["outcomeDifference"][k] > 0 for row in rows)}
                   for k in outcomes[keys[0]]} if rows else {}
        matches[name] = dict(count=len(rows), byYear=roster_by_year, matches=rows, outcomes=summary)
    require(matches["strict"]["count"] <= matches["wide"]["count"] <= matches["sameYearOnly"]["count"],
            "nested coverage")
    result = {
        "schema": "BKL046_ZTF_M20_OVERLAP_RESULT_V1",
        "protocolSha256": hashlib.sha256(protocol_raw).hexdigest(),
        "counts": {"lunar": 21, "control": 7},
        "matched": matches, "nativeExecutions": 0, "scientificClosures": 0,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))