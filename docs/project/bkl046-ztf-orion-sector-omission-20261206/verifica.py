"""Paired leave-one-sector-out sensitivity for the frozen Orion comparison."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

prior = Path(sys.argv[1])
source = Path(sys.argv[2])
output = Path(sys.argv[3])


def pinned(path, sha256):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha256:
        raise ValueError(f"Pin differs: {path}")
    return raw


pinned(prior / "verifica.py", "cb02b24cb377bf053ccb0934ceecd80b5663b02d4eb9d058250990011c3ddfb7")
previous = runpy.run_path(str(prior / "verifica.py"))
old = json.loads(pinned(prior / "riscontro.json", "3014ba53f1a0f208825c6c697f52838ae0bf3ddd09c84fbcfea8767029a289de"))
data = json.loads(pinned(source, old["sourceSha256"]))
[orion] = [field for field in data["fields"] if field["field"] == "Orion"]
pairs = orion["pairs"]
answer = []
for baseline in old["folds"]:
    ids = baseline["heldOutIds"]
    prepared, maps = [], []
    for pair in pairs:
        [fold] = [x for x in pair["comparison"]["folds"] if x["trainingGroup"] == baseline["trainingGroup"]]
        prepared.append({row["id"]: previous["errors"](row, fold) for row in fold["test"]})
        maps.append({row["id"]: tuple(row["sector"]) for row in pair["empiricalMoments"]["stars"]})
    if sorted(prepared[0].keys() & prepared[1].keys()) != ids:
        raise ValueError("Held-out Gaia intersection changed")
    sectors = sorted({m[sid] for m in maps for sid in ids})
    omission = {sector: [sid for sid in ids if all(m[sid] != sector for m in maps)] for sector in sectors}
    if not all(omission.values()):
        raise ValueError("Omission removed all support")
    comparisons = {}
    for control, old_result in baseline["results"].items():
        complete = [previous["comparison"](rows, ids, control, (0.9,)) for rows in prepared]
        for got, frozen in zip(complete, old_result["pairs"], strict=True):
            for name in previous["COLUMNS"]:
                if got["perMetric"][name]["quantileDeltas"]["0.9"] != frozen["perMetric"][name]["quantileDeltas"]["0.9"]:
                    raise ValueError("Frozen P90 contrast changed")
        perturbed = [[previous["comparison"](rows, kept, control, (0.9,)) for rows in prepared]
                     for kept in omission.values()]
        support = [len(set(a["strictWinIds"]) & set(b["strictWinIds"])) for a, b in perturbed]
        bounds = []
        for i in range(len(pairs)):
            metrics = {}
            for name in previous["COLUMNS"]:
                values = [trial[i]["perMetric"][name]["quantileDeltas"]["0.9"] for trial in perturbed]
                metrics[name] = {"min": min(values), "max": max(values), "reduced": sum(x < 0 for x in values)}
            bounds.append(metrics)
        comparisons[control] = {"jointWinsAcrossPairsRange": [min(support), max(support)], "p90DeltaRanges": bounds}
    answer.append({"trainingGroup": baseline["trainingGroup"], "stars": len(ids), "sectorsOmitted": len(sectors),
                   "starsChangingSectorsBetweenPairs": sum(maps[0][sid] != maps[1][sid] for sid in ids),
                   "retainedRange": [min(map(len, omission.values())), max(map(len, omission.values()))],
                   "comparators": comparisons})
with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump({"schema": "BKL046_ZTF_ORION_PAIRED_SECTOR_OMISSION_V1",
               "support": "Drop Gaia IDs associated with the named sector in either pair from both pairs",
               "trainingScalesChanged": False, "nativePixInsightExecution": False,
               "scientificClosures": 0, "folds": answer}, stream, indent=2, allow_nan=False)
    stream.write("\n")