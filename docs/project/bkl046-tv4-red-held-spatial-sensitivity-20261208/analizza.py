"""Measure sensitivity of paired TV4 comparisons to retained sensor regions."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


def load(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"SHA256 mismatch for {path.name}")
    return json.loads(data)


def subsets(tiles):
    yield "full", tiles
    for tile in sorted(tiles):
        yield f"omit_tile_{tile[0]}_{tile[1]}", tiles - {tile}
    for axis, name in enumerate(("row", "column")):
        for index in range(3):
            yield f"omit_{name}_{index}", {tile for tile in tiles if tile[axis] != index}


def direction(values):
    return {key: sum(test(value) for value in values)
            for key, test in (("lower", lambda x: x < 0),
                              ("equal", lambda x: x == 0),
                              ("higher", lambda x: x > 0))}


def run(plan, report):
    held = defaultdict(dict)
    for row in report["details"]:
        if row["role"] != "heldout":
            continue
        key = row["integrationMs"], tuple(row["phaseYX"])
        tile = tuple(row["targetTile"])
        if tile in held[key]:
            raise ValueError(f"Duplicate tile {key}, {tile}")
        held[key][tile] = row
    expected = {(time, tuple(phase)) for time in plan["heldFlatMs"] for phase in plan["phasesYX"]}
    if set(held) != expected:
        raise ValueError("Held observations do not match the protocol")
    tiles = {(y, x) for y in range(3) for x in range(3)}
    cases = []
    summaries = defaultdict(list)
    for (time, phase), tile_rows in sorted(held.items()):
        if set(tile_rows) != tiles or len({tuple(row["frames"]) for row in tile_rows.values()}) != 1:
            raise ValueError("Inconsistent sensor support or frame identity")
        for label, kept in subsets(tiles):
            rows = [tile_rows[tile] for tile in sorted(kept)]
            n = sum(row["samples"] for row in rows)
            reference, *candidates = [dict(
                exceed=sum(row["metrics"][name]["thresholdCount"] for row in rows),
                error=median(row["metrics"][name]["absMeanErrorDn"] for row in rows),
            ) for name in (plan["reference"], *plan["candidates"])]
            for name, result in zip(plan["candidates"], candidates, strict=True):
                count_delta = result["exceed"] - reference["exceed"]
                error_delta = result["error"] - reference["error"]
                entry = dict(flatMs=time, phaseYX=phase, support=label, candidate=name,
                             apertureSamples=n, exceedanceCountDelta=count_delta,
                             exceedancePercentagePointDelta=100 * count_delta / n,
                             medianTilePedestalErrorDeltaDn=error_delta)
                cases.append(entry)
                summaries[name].append(entry)
    summary = {}
    for name, rows in summaries.items():
        rate = [row["exceedancePercentagePointDelta"] for row in rows]
        errors = [row["medianTilePedestalErrorDeltaDn"] for row in rows]
        summary[name] = dict(
            thresholdRangePercentagePoints=[min(rate), max(rate)], thresholdDirection=direction(rate),
            medianErrorRangeDn=[min(errors), max(errors)], medianErrorDirection=direction(errors),
            dominates=max(rate) <= 0 and max(errors) <= 0 and (min(rate) < 0 or min(errors) < 0),
        )
    return dict(schema="BKL046_TV4_RED_HELD_SPATIAL_SENSITIVITY_RESULT_V1",
                evidenceCommit=plan["sourceCommit"], sourceSha256=plan["sourceSha256"],
                heldFlatPairs=2, fourPhasesReusePairs=True, aggregationSupportsPerPhase=16,
                scenarios=len(cases) // len(plan["candidates"]), summary=summary, cases=cases,
                scientificClosures=0, nativeExecutions=0)


if __name__ == "__main__":
    plan_path, report_path = map(Path, sys.argv[1:])
    plan = load(plan_path, "bad46efe19381218079be74cb7cda4eb0762e65224c32c031db08d187ca7a258")
    print(json.dumps(run(plan, load(report_path, plan["sourceSha256"])),
                     indent=2, sort_keys=True, allow_nan=False))
