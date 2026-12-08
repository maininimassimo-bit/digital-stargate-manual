import hashlib
from itertools import combinations, product
import json
from pathlib import Path
from statistics import median, mean
import sys


def require(condition, label):
    if not condition:
        raise ValueError(label)


def identity(pair):
    return pair["year"], pair["group"], pair["baseline"], pair["comparison"]


def describe(values):
    return {"count": len(values), "medianDn2": median(values) if values else None,
            "positive": sum(value > 0 for value in values)}


def analyse(data):
    years = sorted({row[0] for row in data})
    annual = {year: {group: [value for yy, gg, value in data if yy == year and gg == group]
                     for group in ("lunar", "control")} for year in years}
    overlap = [year for year, by_group in annual.items() if all(by_group.values())]
    contrasts, permutations = {}, []
    for year in overlap:
        lunar, control = annual[year]["lunar"], annual[year]["control"]
        contrasts[year] = median(lunar) - median(control)
        pooled = lunar + control
        permutations.append([
            median([pooled[i] for i in chosen]) -
            median([value for i, value in enumerate(pooled) if i not in chosen])
            for chosen in combinations(range(len(pooled)), len(lunar))
        ])
    reference_grid = [mean(values) for values in product(*permutations)]
    observed = mean(contrasts.values())
    require(any(abs(x - observed) < 1e-10 for x in reference_grid), "permutation grid")
    return {
        "pooled": {group: describe([value for _, gg, value in data if gg == group])
                   for group in ("lunar", "control")},
        "annual": {year: {group: describe(values) for group, values in groups.items()}
                   for year, groups in annual.items()},
        "omitYear": {year: {group: describe([value for yy, gg, value in data
                                             if yy != year and gg == group])
                            for group in ("lunar", "control")} for year in years},
        "equalYearWeightMedianDn2": {
            group: median([median(groups[group]) for groups in annual.values() if groups[group]])
            for group in ("lunar", "control")
        },
        "yearMatchedMedianContrastsDn2": contrasts,
        "matchedYears": overlap,
        "equalYearWeightMeanMatchedContrastDn2": observed,
        "conditionalReference": {
            "count": len(reference_grid),
            "atLeastObserved": sum(value >= observed - 1e-10 for value in reference_grid),
            "absoluteAtLeastObserved": sum(abs(value) >= abs(observed) - 1e-10 for value in reference_grid),
            "formalInference": False,
        },
    }


def main(root, output):
    protocol_raw = (root / "protocollo.json").read_bytes()
    protocol = json.loads(protocol_raw)
    sources = {}
    for pin in protocol["sources"]:
        body = (root / pin["file"]).read_bytes()
        require(hashlib.sha256(body).hexdigest() == pin["sha256"]
                and len(body) == pin["bytes"], pin["name"])
        sources[pin["name"]] = json.loads(body)
    robust = {identity(pair): pair for pair in sources["noise"]["pairs"]}
    covariance = {identity(pair): pair for pair in sources["covariance"]["pairs"]}
    require(robust.keys() == covariance.keys() and len(robust) == 19, "pair identities")
    all_visits = [visit for _, _, a, b in robust for visit in (a, b)]
    require(len(set(all_visits)) == 38, "repeated visit")
    rows = {name: [] for name in ("robust", "rawVariance", "correctedVariance", "correctedMinusPointOne",
                                 "correctedPlusPointOne")}
    for key in sorted(robust):
        year, group, _, _ = key
        pair = robust[key]
        corrected = covariance[key]
        values = corrected["diagnostics"]["primary"]["stepTwoMinusOne"]
        require(pair["matched"]["1"]["nCommon"] == pair["matched"]["2"]["nCommon"]
                == corrected["nCommon"], "common support")
        rows["robust"].append((year, group, pair["scaleDifferenceDn2"]))
        rows["rawVariance"].append((year, group, values["0"]["rawVarianceDifference"]))
        for mode, delta in (("correctedVariance", "0"), ("correctedMinusPointOne", "-0.1"),
                            ("correctedPlusPointOne", "0.1")):
            rows[mode].append((year, group, values[delta]["residualVarianceDifference"]))
    result = {
        "schema": "BKL046_ZTF_M20_YEAR_SENSITIVITY_RESULT_V1",
        "protocolSha256": hashlib.sha256(protocol_raw).hexdigest(),
        "distinctVisits": len(set(all_visits)),
        "results": {name: analyse(data) for name, data in rows.items()},
        "nativeExecutions": 0, "scientificClosures": 0,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))