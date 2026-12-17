"""Check M8 local NB659 contrasts while preventing endpoint reuse."""
from hashlib import sha256
from itertools import combinations, product
import json
import math
from pathlib import Path
from statistics import median
import sys

PROTOCOL_PIN = "176f5280636211aed2f2f51eabace2c3ee5c7be22e0a405c96d8359d83107bd2"


def load(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return json.loads(raw.decode("utf-8-sig"))


def quantile(values, q):
    ordered = sorted(values)
    position = q * (len(ordered) - 1)
    left = math.floor(position)
    right = math.ceil(position)
    return ordered[left] + (ordered[right] - ordered[left]) * (position - left)


def expected_counts(rows, scenario):
    shift, tail, vega = scenario
    return [row["predicted"][shift][tail] * 10 ** (-0.4 * vega) for row in rows]


def metrics(pairs, predicted, observed):
    ratios = []
    undefined = 0
    for a, b in pairs:
        contrast = predicted[a] - predicted[b]
        if contrast == 0:
            undefined += 1
        else:
            ratios.append((observed[a] - observed[b]) / contrast)
    if not ratios:
        return dict(pairs=len(pairs), undefined=undefined, medianObservedOverPredicted=None,
                    medianAbsoluteFractionalResidual=None, sameSignFraction=None)
    return dict(pairs=len(pairs), undefined=undefined,
                medianObservedOverPredicted=round(median(ratios), 9),
                medianAbsoluteFractionalResidual=round(median(abs(value - 1.0) for value in ratios), 9),
                sameSignFraction=round(sum(value > 0 for value in ratios) / len(ratios), 9))


def no_shared_endpoints(pairs):
    used = set()
    for a, b in pairs:
        if a not in used and b not in used:
            used.update((a, b))
            yield a, b


def block_pairs(ranking, positions, width, dx, dy):
    def block(point):
        return math.floor(point[0] / width - dx), math.floor(point[1] / width - dy)

    selected = {}
    for a, b in ranking:
        key = block(positions[a])
        if key == block(positions[b]) and key not in selected:
            selected[key] = (a, b)
    return list(selected.values())


def analyze(rows, prior, policy):
    rows = sorted(rows, key=lambda row: (row["row"], row["column"]))
    assert len(rows) == prior["heldBins"] == len({(row["row"], row["column"]) for row in rows})
    distinct = lambda pairs: len({item for pair in pairs for item in pair}) == 2 * len(pairs)
    observed = [row["observedAdu"] for row in rows]
    nominal = expected_counts(rows, policy["nominalScenario"])
    ra0, dec0 = policy["tangentApproxOriginDegrees"]
    xy = [((row["ra"] - ra0) * (3600 * math.cos(math.radians(dec0))), (row["dec"] - dec0) * 3600)
          for row in rows]
    lower, upper = policy["pairSeparationArcsec"]
    candidates = [(abs(nominal[a] - nominal[b]), a, b)
                  for a, b in combinations(range(len(rows)), 2)
                  if lower <= math.dist(xy[a], xy[b]) <= upper]
    threshold = quantile([value for value, _, _ in candidates], policy["nominalContrastQuantile"])
    ranked = [(a, b) for value, a, b in sorted(candidates, key=lambda row: (-row[0], row[1], row[2]))
              if value >= threshold]
    shared = metrics(ranked, nominal, observed)
    assert shared["pairs"] == prior["localContrastPairs"]
    assert abs(shared["medianObservedOverPredicted"] - prior["localContrastScaleP05P50P95"][1]) < 1e-8
    greedy = list(no_shared_endpoints(ranked))
    assert distinct(greedy)
    grid = []
    for width, dx, dy in product(policy["gridWidthsArcsec"], policy["gridPhaseFractions"], policy["gridPhaseFractions"]):
        selected = block_pairs(ranked, xy, width, dx, dy)
        assert distinct(selected)
        grid.append(dict(widthArcsec=width, phaseFractions=[dx, dy], selected=selected, **metrics(selected, nominal, observed)))
    options = product(policy["scenarioShiftsAngstrom"], policy["scenarioTails"], policy["scenarioVegaMagnitude"])
    scenarios = []
    for variant in options:
        predicted = expected_counts(rows, variant)
        scenarios.append(dict(scenario=variant, **metrics(greedy, predicted, observed)))
    usable = [row for row in grid if row["pairs"] >= policy["sparseGridMinimumPairs"]]
    medians = [row["medianObservedOverPredicted"] for row in usable]
    return dict(bins=len(rows), eligiblePairsShared=shared, disjointGreedy=metrics(greedy, nominal, observed),
                disjointEndpoints=greedy, predictedThresholdAdu=threshold, scenarios=scenarios,
                gridCases=grid, gridUsableCount=len(usable),
                gridMedianRange=[min(medians), max(medians)] if medians else None)


def main(source, output):
    policy = load(Path(__file__).with_name("protocollo.json"), PROTOCOL_PIN)
    baseline = load(source, policy["sourceSha256"])
    pointings = {key: analyze(rows, baseline["heldComparisons"][key], policy)
                 for key, rows in baseline["apertureRows"].items()}
    report = dict(schema="BKL046_M8_MUSE_VPHAS_DISJOINT_CONTRAST_V1", pointings=pointings,
                  protocolSha256=PROTOCOL_PIN, sourceSha256=policy["sourceSha256"], observedDataReused=True,
                  observedSelection=False, formalStatisticalCoverage=False, newPointings=0,
                  absoluteDiffuseCalibrationAccepted=False, scientificClosures=0, nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))