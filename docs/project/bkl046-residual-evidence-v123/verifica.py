"""Recompute the published metrics from the archived pixels."""
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
from statistics import median
import sys

root = Path(sys.argv[1])
read = lambda name: (root / name).read_bytes()
digest = lambda raw: sha256(raw).hexdigest()
for name in ("predizioni.json", "riepilogo.json"):
    assert read(name) == read(f"replay/{name}")
report = json.loads(read("riepilogo.json"))
assert digest(read("protocollo.json")) == report["protocolSha256"]
assert digest(read("predizioni.json")) == report["detailsSha256"]
rows = {row["file"]: row for row in report["rows"]}
details = json.loads(read("predizioni.json"))
roles = ("circular", "elliptic", "standard", "focus")
assert len(rows) == len(details) == len(set(x["file"] for x in details)) == 24
assert len({row["visit"] for row in rows.values()}) == 8
assert sum(row["wingPixels"] for row in rows.values()) == report["wingPixels"] == 6332


def compare(a, b):
    assert isclose(a, b, abs_tol=1e-12, rel_tol=1e-12), (a, b)


for detail in details:
    row = rows[detail["file"]]
    observed = detail["observedWing"]
    assert row["wingPixels"] == len(observed)
    compare(sum(observed), row["measuredWingElectrons"])
    denominator = detail["seconds"] * detail["flcFactor"] * detail["ee"] * detail["calSpecRate"]
    compare(detail["observedR10"] / denominator - 1, row["measuredRelativeToCalSpec"])
    for role in roles:
        model = detail["predictions"][role]
        assert len(model["wing"]) == len(observed)
        compare(sum(model["wing"]) / sum(observed) - 1, row[role]["relativeWing"])
        compare(model["r10"] / denominator - 1, row[role]["relativeToCalSpec"])

assert len(report["byChipBand"]) == 6
for group in report["byChipBand"]:
    cells = [row for row in rows.values() if (row["chip"], row["band"]) == (group["chip"], group["band"])]
    assert len(cells) == group["exposures"] == {1: 2, 2: 6}[group["chip"]]
    compare(median(abs(r["measuredRelativeToCalSpec"]) for r in cells), group["measuredMedianAbsCalSpec"])
    for role in roles:
        for field in ("relativeWing", "relativeToCalSpec"):
            compare(median(abs(r[role][field]) for r in cells), group[role][field])
assert report["nativeExecutions"] == 0 and not report["scientificClosure"]
data = dict(reportSha256=digest(read("riepilogo.json")), programSha256=digest(read("misura.py")),
            byteIdenticalReplay=True, matchedPixelSupport=True, axesClosed=0, wingPixels=6332,
            exposures=24, visits=8, byChipBand=report["byChipBand"])
with (root / "verifica.json").open("x", encoding="utf-8", newline="\n") as output:
    json.dump(data, output, indent=2, sort_keys=True, allow_nan=False)
    output.write("\n")
