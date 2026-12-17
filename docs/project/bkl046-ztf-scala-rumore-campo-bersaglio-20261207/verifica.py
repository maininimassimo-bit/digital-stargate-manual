from hashlib import sha256
import json
from math import isclose, isfinite, log
from pathlib import Path
from statistics import median
import sys

INPUT_SHA256 = "bf807e27d6c438edb8e0df493ad6b9d4e8f80366d06558748d66e1b9c58c1587"
FIELDS = {"M20": ("OrionToM20", "M20ToOrion", 5),
          "Orion": ("M20ToOrion", "OrionToM20", 2)}


def demand(condition, reason):
    if not condition:
        raise ValueError(reason)


def compare(external, other, count):
    held_out = external["heldOut"]
    demand(len(held_out) == count, "Changed cohort")
    roster = [set(x[:8] for x in row["exposures"]) for row in held_out]
    opposite = {x[:8] for row in other["heldOut"] for x in row["exposures"]}
    demand(len(set.union(*roster)) == 2 * count and all(nights.isdisjoint(opposite) for nights in roster),
           "Training night overlap")
    scales = [row["measuredScale"] for row in held_out]
    external_factor = external["trainingFactor"]
    demand(all(isfinite(s) and s > 0 for s in scales)
           and external_factor == median(row["measuredScale"] for row in other["heldOut"]),
           "Invalid source scale")
    rows = []
    for index, row in enumerate(held_out):
        internal_factor = median(scales[:index] + scales[index + 1:])
        measured = scales[index]
        errors = dict(unit=abs(log(measured)), otherField=abs(log(measured / external_factor)),
                      targetField=abs(log(measured / internal_factor)))
        for key, source in (("unit", "errorBefore"), ("otherField", "errorAfter")):
            demand(isclose(errors[key], row[source], abs_tol=1e-14), "Source error replay")
        rows.append(dict(exposures=row["exposures"], measuredScale=measured,
                         targetFieldFactor=internal_factor, errors=errors))
    keys = ("unit", "otherField", "targetField")
    counts = {}
    for baseline in keys[:2]:
        losses = wins = ties = 0
        for row in rows:
            a = row["errors"]["targetField"]
            b = row["errors"][baseline]
            if isclose(a, b, rel_tol=0, abs_tol=1e-12):
                ties += 1
            elif a < b:
                wins += 1
            else:
                losses += 1
        counts[baseline] = dict(wins=wins, ties=ties, losses=losses)
    return dict(pairs=rows, trainingPairsPerFold=count - 1, targetFieldComparison=counts,
                medianErrors={key: median(r["errors"][key] for r in rows) for key in keys})


def main(path):
    raw = Path(path).read_bytes()
    demand(sha256(raw).hexdigest() == INPUT_SHA256, "Source digest drift")
    source = json.loads(raw)
    demand(source["uniqueNights"] == 14 and len(source["routes"]) == 8
           and source["scientificClosures"] == source["nativeExecutions"] == 0,
           "Unexpected evidence scope")
    result = {}
    for route, values in source["routes"].items():
        result[route] = {field: compare(values[external], values[other], count)
                         for field, (external, other, count) in FIELDS.items()}
    return dict(schema="BKL046_ZTF_BLANK_SCALE_TARGET_FIELD_HELDOUT_V1",
                sourceSha256=INPUT_SHA256, uniqueNights=14, routes=result,
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1]), sort_keys=True, indent=2, allow_nan=False))