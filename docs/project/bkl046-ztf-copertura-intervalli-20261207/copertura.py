from hashlib import sha256
import json
from pathlib import Path
import runpy
from statistics import mean
import sys

LEVELS = ((1., .6826894921370859), (1.959963984540054, .95))
PINS = {
    "crossCode": "d13ac7264618b7283069c2f52c8255af0b0e97ece6131b140c8081da2eb8b384",
    "crossReport": "bf807e27d6c438edb8e0df493ad6b9d4e8f80366d06558748d66e1b9c58c1587",
    "targetReport": "cf1447e8cc7eb25fdd6995f94a16a28b98fca203dd708927ee3fa16723cb01eb",
}
FACTORS = ("unit", "otherField", "targetField")


def pinned(path, name):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != PINS[name]:
        raise ValueError("Source changed: " + name)
    return raw


def compare(samples, transfer, calibration):
    records = []
    for (dates, scores, scale), cross, target in zip(samples, transfer["heldOut"],
                                                    calibration["pairs"], strict=True):
        if not (dates == cross["exposures"] == target["exposures"]
                and scale == cross["measuredScale"] == target["measuredScale"]):
            raise ValueError("Pair or score scale changed")
        factors = dict(unit=1., otherField=transfer["trainingFactor"],
                       targetField=target["targetFieldFactor"])
        levels = []
        for threshold, nominal in LEVELS:
            counts = {key: sum(abs(score) <= threshold * factor for score in scores)
                      for key, factor in factors.items()}
            levels.append(dict(nominal=nominal, inside=counts,
                               absoluteErrors={key: abs(value / len(scores) - nominal)
                                               for key, value in counts.items()}))
        records.append(dict(exposures=dates, positions=len(scores), levels=levels))
    summary = []
    for index, (_, nominal) in enumerate(LEVELS):
        errors = {key: mean(row["levels"][index]["absoluteErrors"][key] for row in records)
                  for key in FACTORS}
        wins = {key: sum(row["levels"][index]["absoluteErrors"][key]
                         < row["levels"][index]["absoluteErrors"]["unit"] for row in records)
                for key in FACTORS[1:]}
        summary.append(dict(nominal=nominal, meanPairAbsoluteErrors=errors, winsAgainstUnit=wins))
    return dict(pairs=records, summary=summary)


def main(code, cross_path, target_path, m20, orion):
    pinned(code, "crossCode")
    shared = runpy.run_path(code)
    cross = json.loads(pinned(cross_path, "crossReport"))
    target = json.loads(pinned(target_path, "targetReport"))
    fields = {"M20": (shared["read"](m20, "M20"), "OrionToM20"),
              "Orion": (shared["read"](orion, "Orion"), "M20ToOrion")}
    output = {}
    for route, transfer in cross["routes"].items():
        grid, weight, method = route.split("/")
        rank = ("earlier", "later").index(grid)
        output[route] = {
            field: compare(shared["normalized"](dataset, rank, weight, method),
                           transfer[direction], target["routes"][route][field])
            for field, (dataset, direction) in fields.items()
        }
    return dict(schema="BKL046_ZTF_HELDOUT_INTERVAL_COVERAGE_V1", routes=output,
                uniqueNights=14, pinnedInputs=PINS, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*sys.argv[1:]), indent=2, sort_keys=True, allow_nan=False))