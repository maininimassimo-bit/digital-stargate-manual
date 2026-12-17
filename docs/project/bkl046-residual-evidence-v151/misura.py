"""Audit independence under source and acquisition provenance."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import expm1, log
from pathlib import Path
import sys


def read(path, expected):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == expected, path
    return raw


def evaluate(rows):
    keys = {(item["exposure"], item["sci"], item["source"]) for item in rows}
    if len(keys) != len(rows):
        raise ValueError("DUPLICATE_OCCURRENCE")
    roots = {}

    def root(key):
        roots.setdefault(key, key)
        while roots[key] != key:
            roots[key] = roots[roots[key]]
            key = roots[key]
        return key

    locations = defaultdict(set)
    for row in rows:
        expected_fields = {"exposure", "sci", "source", "visit"}
        if set(row) != expected_fields or any(not row[k] for k in expected_fields):
            raise ValueError("MISSING_PROVENANCE")
        location = ("exposure", row["exposure"])
        source = ("source", row["source"])
        visit = ("visit", row["visit"])
        roots[root(source)] = root(location)
        roots[root(visit)] = root(location)
        locations[row["exposure"]].add(row["visit"])
    if any(len(visits) != 1 for visits in locations.values()):
        raise ValueError("CONFLICTING_EXPOSURE_VISIT")
    groups = defaultdict(list)
    for row in rows:
        groups[root(("exposure", row["exposure"]))].append(row)
    out = []
    for group in groups.values():
        out.append(dict(visits=sorted({r["visit"] for r in group}),
                        exposures=sorted({r["exposure"] for r in group}),
                        sources=len({r["source"] for r in group}), occurrences=len(group)))
    return sorted(out, key=lambda x: x["exposures"])


def extract(data, visit, route):
    rows = []
    for name, exposure in data["exposures"].items():
        chips = exposure if route == "embedded" else exposure["chips"]
        for sci, chip in chips.items():
            if "diagnostic" not in chip:
                continue
            fixed, peak = (chip["diagnostic"]["matches"][k] for k in ("fixed7", "peak3"))
            assert peak["state"] == fixed["state"]
            if fixed["state"] != "MEASURED":
                continue
            ids = [point["sourceId"] for point in fixed["rows"]]
            assert ids == [point["sourceId"] for point in peak["rows"]]
            assert all(i.isdecimal() for i in ids) and len(set(ids)) == len(ids) == fixed["holdout"]
            rows.extend(dict(exposure=name, sci=sci, source=i, visit=visit) for i in ids)
    return rows


def describe(rows):
    counts = Counter(r["source"] for r in rows)
    exposures = sorted({r["exposure"] for r in rows})
    split = set(exposures[:len(exposures) // 2])
    left = {r["source"] for r in rows if r["exposure"] in split}
    right = set(r["source"] for r in rows if r["exposure"] not in split)
    return dict(occurrences=len(rows), exposures=len(exposures), uniqueSources=len(counts),
                repeatedSources=sum(n > 1 for n in counts.values()), maxMultiplicity=max(counts.values()),
                occurrencesBeyondOnePerSource=len(rows) - len(counts),
                fixedExposureSplit=dict(left=sorted(split), right=sorted(set(exposures) - split),
                                        sharedSources=len(left & right)),
                provenanceComponents=evaluate(rows))


def fixtures():
    def row(exposure, source, visit):
        return dict(exposure=exposure, sci="1", source=source, visit=visit)
    a, b = row("x", "1", "v1"), row("y", "2", "v2")
    assert len(evaluate([a, b])) == 2
    assert len(evaluate([a, b, row("z", "1", "v2")])) == 1
    assert len(evaluate([a, row("y", "2", "v1")])) == 1
    checks = [( [a, a], "DUPLICATE_OCCURRENCE"),
              ( [a, dict(b, source="")], "MISSING_PROVENANCE"),
              ( [a, row("x", "3", "v2")], "CONFLICTING_EXPOSURE_VISIT")]
    for rows, code in checks:
        try:
            evaluate(rows)
        except ValueError as error:
            assert str(error) == code
        else:
            raise AssertionError(code)
    return dict(disjointSeparated=True, transitiveOverlapMerged=True, visitMergedWithoutRepeatedId=True,
                invalidRejected=[code for _, code in checks])


def main():
    root, volume, output = map(Path, sys.argv[1:])
    proto_path = root / "protocollo.json"
    protocol = json.loads(proto_path.read_bytes())
    for entry in protocol["priorIA"]:
        read(volume / entry["folder"] / "riscontro.json", entry["sha"])
    all_rows, by_visit = [], {}
    for key, entry in protocol["inputs"].items():
        raw = read(volume / entry["folder"] / "riepilogo.json", entry["sha"])
        rows = extract(json.loads(raw), key, entry["route"])
        assert len(rows) == entry["recordCount"]
        by_visit[key] = describe(rows)
        all_rows.extend(rows)
    ids = [{r["source"] for r in all_rows if r["visit"] == visit} for visit in by_visit]
    combined = describe(all_rows)
    nominal_counts = {"asOccurrences": len(all_rows), "asDistinctSources": combined["uniqueSources"]}
    illustration = {
        label: dict(n=n, zeroEventsUpperRisk=-expm1(-log(1400) / n),
                    meetsOnePercentAssumingIndependence=1400 * 99**n <= 100**n)
        for label, n in nominal_counts.items()
    }
    report = dict(schema=protocol["schema"], protocolSha256=sha256(proto_path.read_bytes()).hexdigest(),
                  cases=fixtures(), visitReports=by_visit, all=combined, illustrativeZeroEvents=illustration,
                  betweenVisitSharedSources=len(ids[0] & ids[1]),
                  historicalData=True, eligibleIndependentConfirmatoryUnits=0,
                  modelCalls=0, scientificClosures=0, nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()
