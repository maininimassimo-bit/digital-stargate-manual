"""Report sensitivity of M20 pair photometry and matched-visit repeatability."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

PLAN_SHA = "9feb2c1ee51d453f6a6274a66127e1c08155abea99b5daa331ccf061227b77cb"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"SOURCE_HASH:{path.name}")
    return json.loads(raw.decode("utf-8-sig"))


def key(row):
    return row["faint"], row["bright"]


def grouped(catalog_rows, repeat_rows, edges):
    groups = {}
    for row in catalog_rows + repeat_rows:
        pair = key(row)
        separation = row["separation"]
        slot = next(i for i, (low, high) in enumerate(zip(edges, edges[1:]))
                    if low <= separation < high or i == len(edges)-2 and separation == high)
        previous = groups.setdefault(pair, slot)
        if previous != slot:
            raise ValueError("PAIR_SEPARATION_DRIFT")
    return groups


def gains(rows, fields, offset=0):
    values = defaultdict(list)
    for row in rows:
        first, second = (abs(row[field] + offset) for field in fields)
        values[key(row)].append((first, second))
    return {pair: median(first for first, _ in sample) - median(second for _, second in sample)
            for pair, sample in values.items()}


def summarize(groups, catalog_rows, repeat_rows, edges, exclude=None, omit=(), zero_shift=0):
    cat = gains([row for row in catalog_rows if key(row) != exclude and row["visit"] not in omit],
                ("adjustedFaintSingle", "adjustedFaintJoint"), zero_shift)
    repeat = gains([row for row in repeat_rows if key(row) != exclude and set(row["visits"]).isdisjoint(omit)],
                   ("singleDelta", "jointDelta"))
    actual = set(groups) - ({exclude} if exclude else set())
    if set(cat) != actual or set(repeat) != actual:
        raise ValueError("PAIR_COVERAGE_DRIFT")
    result = []
    for i, (low, high) in enumerate(zip(edges, edges[1:])):
        pairs = sorted(pair for pair in actual if groups[pair] == i)
        result.append(dict(bounds=[low, high], pairs=len(pairs), catalogMedianGain=median(cat[p] for p in pairs),
                           repeatabilityMedianGain=median(repeat[p] for p in pairs),
                           catalogImproved=sum(cat[p] > 0 for p in pairs),
                           repeatabilityImproved=sum(repeat[p] > 0 for p in pairs),
                           bothImproved=sum(cat[p] > 0 and repeat[p] > 0 for p in pairs)))
    return result


def main(catalog_path, repeat_path, output):
    policy = checked(Path(__file__).with_name("protocollo.json"), PLAN_SHA)
    catalog = checked(catalog_path, policy["catalogComparisonSha256"])
    repeats = checked(repeat_path, policy["matchedRepeatabilitySha256"])
    cat = [row for row in catalog["observations"] if row["status"] == "COMPARED"]
    repeat = [row for row in repeats["repeatability"] if row.get("singleDelta") is not None
              and row.get("jointDelta") is not None]
    edges = policy["separationBinsArcsec"]
    groups = grouped(cat, repeat, edges)
    blocks = sorted({tuple(row["visits"]) for row in repeat})
    if (len(cat), len(repeat), len(groups), len(blocks)) != (287,142,29,5):
        raise ValueError("SOURCE_COVERAGE")
    flattened = [visit for block in blocks for visit in block]
    if len(flattened) != len(set(flattened)) or set(flattened) != {row["visit"] for row in cat}:
        raise ValueError("VISIT_BLOCK_PARTITION")
    scenarios = [dict(kind="baseline", result=summarize(groups, cat, repeat, edges))]
    scenarios += [dict(kind="dropVisitBlock", excluded=block, result=summarize(groups, cat, repeat, edges, omit=block))
                  for block in blocks]
    scenarios += [dict(kind="dropSourcePair", excluded=pair, result=summarize(groups, cat, repeat, edges, exclude=pair))
                  for pair in sorted(groups)]
    scenarios += [dict(kind="additiveStress", offset=offset,
                       result=summarize(groups, cat, repeat, edges, zero_shift=offset))
                  for offset in policy["stressOffsetsMagnitude"]]
    report = dict(schema="BKL046_ZTF_M20_PAIR_SENSITIVITY_RESULT_V1", protocolSha256=PLAN_SHA,
                  catalogMeasurements=len(cat), matchedRepeatMeasurements=len(repeat), scenarios=scenarios,
                  nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, indent=2, allow_nan=False, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(argument) for argument in sys.argv[1:]))
