"""Enumerate all maximum-cardinality ZTF M20 matches under the original calipers."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from statistics import median
import sys


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def read(path, digest=None):
    raw = path.read_bytes()
    if digest is not None:
        need(sha256(raw).hexdigest() == digest.lower(), str(path))
    return json.loads(raw)


def rows(root, protocol):
    source = {key: read(root / "fonti" / f"{key}.json", digest)
              for key, (_, digest) in protocol["sources"].items()}
    lunar = [("lunar", row["dark"], row["bright"]) for row in source["plan"]["lunar"]]
    control = [("control", row["earlier"], row["later"]) for row in source["plan"]["controls"]]
    keys = {(a["ref"], b["ref"]) for _, a, b in lunar + control}
    need(len(lunar) == 21 and len(control) == 7 and len(keys) == 28 and
         len({ref for key in keys for ref in key}) == 56, "Frozen distinct visits")
    joined = {}
    for kind in ("intensity", "robust", "covariance"):
        values = source[kind]["pairs"]
        index = {(r["baseline"], r["comparison"]): r for r in values}
        need(len(values) == len(index) == len(keys) and set(index) == keys, kind)
        joined[kind] = index

    result = {}
    for group, a, b in lunar + control:
        key = (a["ref"], b["ref"])
        year = int(a["night"][:4])
        i, r, c = (joined[kind][key] for kind in ("intensity", "robust", "covariance"))
        need(year == int(b["night"][:4]) and
             all(x["year"] == year and x["group"] == group for x in (i, r, c)), "Pair roster")
        need(r["matched"]["1"]["nCommon"] == r["matched"]["2"]["nCommon"] == c["nCommon"],
             "Common noise sample")
        s0, s1 = c["seeing"]
        features = dict(deltaSeeing=s1-s0,deltaAirmass=b["air"]-a["air"],
                        deltaMagZp=c["deltaZeroPointMagnitude"],meanSeeing=(s0+s1)/2,
                        meanAirmass=(a["air"]+b["air"])/2,epochDays=(a["jd"]+b["jd"])/2)
        noise = c["diagnostics"]["primary"]["stepTwoMinusOne"]["0"]
        measured = dict(localIntensityDn=i["comparisonMinusBaselineDn"],
                        robustNoiseDn2=r["scaleDifferenceDn2"],rawNoiseDn2=noise["rawVarianceDifference"],
                        correctedNoiseDn2=noise["residualVarianceDifference"])
        result[key] = (year, group, features, measured)
    return result


def annual_assignments(roster, year, scales, cap):
    lunar = sorted(k for k, row in roster.items() if row[:2] == (year, "lunar"))
    control = sorted(k for k, row in roster.items() if row[:2] == (year, "control"))
    neighbors = {}
    for c in control:
        neighbors[c] = []
        for l in lunar:
            distance = tuple((roster[l][2][name] - roster[c][2][name]) / scale
                             for name, scale in scales.items())
            if cap is None or all(abs(x) <= cap for x in distance):
                neighbors[c].append(l)

    def visit(index, used):
        if index == len(control):
            yield ()
        else:
            c = control[index]
            yield from visit(index + 1, used)
            for l in neighbors[c]:
                if l not in used:
                    for tail in visit(index + 1, used | {l}):
                        yield ((l, c),) + tail

    assignments = list(visit(0, set()))
    best = max(map(len, assignments))
    maximal = [assignment for assignment in assignments if len(assignment) == best]
    return best, maximal


def quantile_bounds(roster, assignment_results, baseline):
    result = {}
    for metric in next(iter(roster.values()))[3]:
        def statistic(edges):
            return median(roster[l][3][metric]-roster[c][3][metric] for l, c in edges)

        ranked = sorted((statistic(edges), edges) for edges in assignment_results)
        values = [value for value, _ in ranked]
        result[metric] = {
            "minimumMedian": ranked[0][0], "maximumMedian": ranked[-1][0],
            "minimumWitness": ranked[0][1], "maximumWitness": ranked[-1][1],
            "positiveMedians": sum(x > 0 for x in values), "negativeMedians": sum(x < 0 for x in values),
            "zeroMedians": values.count(0), "originalSelectedMedian": statistic(baseline),
        }
    return result


def main(root, output):
    pins = read(root / "impronte.json")
    protocol = read(root / "protocollo-originale.json", pins["protocol"])
    baseline = read(root / "riscontro-originale.json", pins["baseline"])
    need(baseline["protocolSha256"] == pins["protocol"], "Source protocol mismatch")
    roster = rows(root, protocol)
    years = sorted({row[0] for row in roster.values()})
    reports = {}
    for name, cap in [("strict", protocol["caliperMultipliers"][0]),
                      ("wide", protocol["caliperMultipliers"][1]), ("sameYearOnly", None)]:
        annual = {year: annual_assignments(roster, year, protocol["features"], cap) for year in years}
        historical = baseline["matched"][name]
        original = tuple(sorted((tuple(row["lunar"]),tuple(row["control"])) for row in historical["matches"]))
        assignments = tuple(tuple(sorted(edge for group in year_groups for edge in group))
                            for year_groups in product(*(a[1] for a in annual.values())))
        need(sum(a[0] for a in annual.values()) == historical["count"] and
             original in assignments and len(assignments) == len(set(assignments)), "Maximum and original matches")
        outcomes = quantile_bounds(roster, assignments, original)
        need(all(outcomes[k]["originalSelectedMedian"] == v["median"]
                 for k, v in historical["outcomes"].items()), "Exact original medians")
        reports[name] = dict(maximumMatches=historical["count"],assignmentCount=len(assignments),
                             byYear={year:dict(matches=a[0],choices=len(a[1])) for year,a in annual.items()},
                             outcomes=outcomes)
    result = dict(schema="BKL046_ZTF_M20_MATCH_ENUMERATION_V1", results=reports,
                  inputDigests=pins, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")
    for name, report in reports.items():
        print(name, report["assignmentCount"],
              {k:[round(v["minimumMedian"],3),round(v["maximumMedian"],3),v["positiveMedians"]]
               for k,v in report["outcomes"].items()})


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
