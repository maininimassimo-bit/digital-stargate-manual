"""Count continuum controls by minimum brightness mismatch, with frozen geometry."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

CODE_SHA = "1a17a9af4e9ae84c5f5b0da442905d3e10da1b413c959eb07d8eb92da12a6cbc"
REPORT_SHA = "e30ef02fd76b2eab3121012fea264ff15f5dc9081fee7b9c9e016726f8d1816e"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


class DiagnosticPlan:
    def __init__(self, path):
        plan = json.loads(path.read_bytes())
        plan["widerMagnitudeDifference"] = 100
        self.raw = json.dumps(plan, sort_keys=True).encode()

    def read_bytes(self):
        return self.raw


def main():
    archive, runtime, support, out = map(Path, sys.argv[1:])
    work = archive/"BKL046-NGC1850-MUSE-controlli-visite-estese-20261203"
    original = work/"seleziona.py"
    source = checked(original, CODE_SHA).decode()
    setup, boundary, _ = source.partition('result = namespace["main"]')
    if not boundary:
        raise ValueError("Frozen setup boundary missing")
    sys.argv = [str(original), str(archive), str(work), str(runtime), str(support)]
    ctx = {"__name__": "pinned_setup", "__file__": str(original)}
    exec(compile(setup, str(original), "exec"), ctx)
    previous = json.loads(checked(work/"riscontro.json", REPORT_SHA))
    plan = DiagnosticPlan(work/"protocollo.json")
    census = ctx["namespace"]["main"](archive, runtime, plan)
    if [r for r in census["rows"] if r["deltaG"] <= 1] != previous["rows"]:
        raise ValueError("Unable to reproduce all original candidate rows")
    product_rows = previous["visitProducts"]
    products = [item["product"] for item in product_rows]
    if len(products) != 4:
        raise ValueError("Unexpected visit roster")
    rows = census["rows"]
    coverage = dict()
    for cut in (1, 1.5, 2, 2.5, 3, 5, 100):
        subset = [r for r in rows if r["deltaG"] <= cut]
        count_by_visit = {p: sum(bool(r["visits"].get(p, {}).get("passes")) for r in subset)
                          for p in products}
        counts = [sum(bool(r["visits"].get(p, {}).get("passes")) for p in products) for r in subset]
        coverage[str(cut)] = dict(candidates=len(subset), singleVisitByProduct=count_by_visit,
                                  atLeastTwo=sum(n>=2 for n in counts), allFour=sum(n==4 for n in counts))

    def feasible(p):
        return [r for r in rows if all(r["visits"].get(i, {}).get("passes") for i in p)]

    combinations_out = []
    for p in [*combinations(products, 2), tuple(products)]:
        subset = feasible(p)
        combinations_out.append(dict(products=list(p), count=len(subset),
            nearest=[dict(sourceId=r["sourceId"], g=r["g"], deltaG=r["deltaG"],
                          candidateCutoutCentersWorldByProduct={
                            key:r["visits"][key]["spectralCutoutCenterWorld"] for key in p})
                     for r in subset[:3]]))
    report = dict(schema="BKL046_NGC1850_CONTROL_MAGNITUDE_FRONTIER_V1", selectorSha256=CODE_SHA,
                  priorReportSha256=REPORT_SHA, visits=product_rows, thresholds=coverage,
                  overlap=combinations_out, continuumOnly=True, spectrumMeasured=False,
                  scientificClosures=0, nativePixInsightRuns=0)
    with out.open("x", encoding="utf-8", newline="\n") as f:
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False), file=f)
    print(json.dumps(dict(allFour=coverage["100"]["allFour"], closest=combinations_out[-1]["nearest"][0]["deltaG"])))


if __name__ == "__main__":
    main()
