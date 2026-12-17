"""Verify the held-out arithmetic and compare identical Gaia sources across exposures."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

root = Path(sys.argv[1])
raw = (root/"riepilogo.json").read_bytes()
assert raw == (root/"replay"/"riepilogo.json").read_bytes()
report = json.loads(raw)
plan = (root/"protocollo.json").read_bytes()
assert sha256(plan).hexdigest() == report["protocolSha256"]
threshold = json.loads(plan)["descriptiveThresholdPx"]
assert threshold == .25
assert len(report["fields"]) == 4
roles = dict()
fields = dict()
modes = ("raw", "translation", "affine")


def summary(values):
    x = sorted(values)
    position = .9*(len(x)-1)
    left = int(position)
    return dict(median=median(x), p90=x[left]+(x[left+1]-x[left])*(position-left),
                withinQuarterPixel=sum(value <= threshold for value in x))


for cell in report["fields"]:
    counts = Counter(row["state"] for row in cell["rows"])
    assert counts == cell["counts"]
    result = cell["result"]
    assert result["state"] == "HELDOUT_EVALUATED"
    good = {}
    training_ids = []
    for row in cell["rows"]:
        source = row["sourceId"]
        role = ("training", "holdout")[sha256(source.encode()).digest()[0] % 2]
        assert roles.setdefault(source, role) == row["role"] == role
        if "heldout" in row:
            assert role == "holdout" and row["state"] == "MEASURED" and source not in good
            good[source] = row["heldout"]
        if role == "training" and row["state"] == "MEASURED":
            training_ids.append(source)
    assert list(good) == result["holdoutIds"] and len(good) == result["holdout"]
    assert training_ids == result["trainingIds"] and len(training_ids) == result["training"]
    assert set(training_ids).isdisjoint(good)
    for mode in modes:
        for key, value in summary([row[mode] for row in good.values()]).items():
            assert abs(value-result["metrics"][mode][key]) < 1e-12
    fields[cell["observation"],cell["chip"]] = good

paired = {}
for chip in (1, 2):
    short, long = (fields[obs,chip] for obs in ("iaby01kjq", "iaby01khq"))
    common = sorted(set(short)&set(long))
    paired[chip] = dict(common=len(common), shortOnly=len(short)-len(common), longOnly=len(long)-len(common), models={})
    for mode in modes:
        scores = [(short[identity][mode], long[identity][mode]) for identity in common]
        paired[chip]["models"][mode] = dict(short=summary([a for a,_ in scores]), long=summary([b for _,b in scores]),
                                           medianLongMinusShort=median(b-a for a,b in scores))
result = dict(reportSha256=sha256(raw).hexdigest(), byteIdenticalReplay=True, scientificClosures=0,
              independentOfTrainingBySource=True, evaluatedCells=4, pairedOnSameSource=paired)
with (root/"verifica.json").open("x", encoding="utf-8", newline="\n") as output:
    json.dump(result, output, indent=2, sort_keys=True, allow_nan=False)
    output.write("\n")
print(json.dumps(paired))
