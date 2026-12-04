"""Identify the changed band for the most sensitive control-grid contrast."""
import hashlib
import json
from math import log, isclose
from pathlib import Path
import sys

grid, controls, output = map(Path, sys.argv[1:])
raw = grid.read_bytes()
pin = "208673a5cfc11d9d3b3abe2f2ea4ba2740037448b529151d9644651a8405c65d"
if hashlib.sha256(raw).hexdigest() != pin:
    raise ValueError("Archived model grid changed")
observations = json.loads(raw)
changes = json.loads(controls.read_bytes())
if changes["factorTargetReportSha256"] != pin:
    raise ValueError("Control comparison refers to a different grid")
extreme, summary = max(((step, row) for row in changes["summaries"] for step in row["factorSteps"]),
                       key=lambda pair: abs(pair[0]["targetEffect"]))
visit, = [r["product"] for r in observations["rows"] if r["midUtc"] == summary["utc"]]
ref = observations["reference"]
target, companion = "4661271076597871488", "4661271072268077952"
models = observations["fittedModels"]


def diff(band, source=None):
    def delta(m):
        def fn(pid, source):
            return log(models[pid][source][m]["filters"][band]["counts"])
        if source is not None:
            return fn(visit, source)-fn(ref, source)
        return fn(visit, target)-fn(visit, companion)-fn(ref, target)+fn(ref, companion)
    return delta(extreme["toModel"])-delta(extreme["fromModel"])


red, intermediate = diff("F673N"), diff("F656N")
if not isclose(red-intermediate, extreme["targetEffect"], abs_tol=1e-12):
    raise ValueError("Band decomposition did not reproduce the contrast")
report = dict(date=summary["utc"], change=extreme, logChanges=dict(F673N=red,F656N=intermediate),
              logChangesBySource={sid:{b:diff(b,sid) for b in ("F673N","F656N")}
                                  for sid in (target,companion)},
              associatedGridSha256=pin, controlComparisonSha256=hashlib.sha256(controls.read_bytes()).hexdigest())
with output.open("x", encoding="utf-8", newline="\n") as out:
    print(json.dumps(report,indent=2,sort_keys=True),file=out)
print(json.dumps(report,sort_keys=True))
