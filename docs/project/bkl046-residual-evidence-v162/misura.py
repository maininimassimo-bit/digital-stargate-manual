"""Check whether the same stored binary32 samples can satisfy shared selectors."""
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import json
import struct
import sys

MIN_CODE = 1 << 23
MAX_CODE = (1 << 24) - 1


def require(ok, message):
    if not ok:
        raise ValueError(message)


def identity(row):
    return row["caseId"], row["endpointId"], row["globalField"]


def sample(record):
    raw = bytes.fromhex(record["littleEndianHex"])
    bits, = struct.unpack("<I", raw)
    exponent = bits >> 23
    require(0 < exponent < 255 and record["exponentBits"] == exponent and record["sign"] == 0,
            "positive normal sample")
    code = MIN_CODE + (bits & (MIN_CODE - 1))
    step = Fraction(2) ** (exponent - 150)
    require(Fraction(record["spacing"]) == step and Fraction(record["value"]) == code * step,
            "exact binary32 decode")
    return (record["file"], record["sampleIndex"]), (code, exponent), step


def components(rows):
    incident = defaultdict(list)
    for index, (left, right, _, _) in enumerate(rows):
        incident[left].append(index)
        incident[right].append(index)
    visited = set()
    for origin in sorted(incident):
        if origin in visited:
            continue
        pending = [origin]
        visited.add(origin)
        nodes, indices = [], set()
        while pending:
            node = pending.pop()
            nodes.append(node)
            for index in incident[node]:
                indices.add(index)
                for neighbor in rows[index][:2]:
                    if neighbor not in visited:
                        pending.append(neighbor)
                        visited.add(neighbor)
        yield sorted(nodes), [rows[index] for index in sorted(indices)]


def solve(nodes, rows, addresses, budget):
    # Edge (u,v,c) is x[v] <= x[u]+c. Zero is a bound-anchor vertex.
    indices = {node: i for i, node in enumerate(nodes, 1)}
    bounds = [(0, 0)]
    edges = []
    for node, i in indices.items():
        native = addresses[node][0]
        low, high = (MIN_CODE, MAX_CODE) if budget is None else (
            max(MIN_CODE, native - budget), min(MAX_CODE, native + budget))
        bounds.append((low, high))
        edges.extend(((0, i, high), (i, 0, -low)))
    for left, right, low, high in rows:
        u, v = indices[left], indices[right]
        edges.extend(((v, u, high), (u, v, -low)))
    values = [0] * len(bounds)
    for _ in values:
        changed = False
        for u, v, limit in edges:
            if values[v] > values[u] + limit:
                values[v] = values[u] + limit
                changed = True
        if not changed:
            break
    else:
        return False
    codes = [value - values[0] for value in values]
    require(all(lo <= code <= hi for code, (lo, hi) in zip(codes, bounds, strict=True)),
            "solver bound verification")
    require(all(lo <= codes[indices[a]] - codes[indices[b]] <= hi for a, b, lo, hi in rows),
            "solver pair verification")
    return True


def self_check():
    a, b, c = ("test", 0), ("test", 1), ("test", 2)
    addr = {n: (MIN_CODE + 8, 124) for n in (a, b, c)}
    nodes = [a, b, c]
    require(solve(nodes, [(a, b, 2, 2), (b, c, 2, 2)], addr, 2), "feasible chain")
    require(not solve(nodes, [(a, b, 2, 2), (b, c, 2, 2)], addr, 1), "bounded chain")
    require(not solve(nodes, [(a, b, 1, 1), (b, c, 1, 1), (c, a, 1, 1)], addr, None),
            "incompatible cycle")
    require(not solve(nodes, [(a, b, 1, 1), (a, b, 2, 2)], addr, None), "shared pair conflict")


def audit(first, second):
    lattice = {identity(row): row for row in first["comparisons"]}
    constructive = {identity(row): row for row in second["comparisons"]}
    require(len(lattice) == len(constructive) == len(first["comparisons"]) ==
            len(second["comparisons"]) == 580 and lattice.keys() == constructive.keys(), "complete join")
    addresses, rows = {}, []
    historical_cases = set()
    excluded = 0
    for key, original in sorted(lattice.items()):
        reference = Fraction(original["referenceExact"])
        constructed = constructive[key]
        require(reference != 0 and Fraction(constructed["referenceExact"]) == reference
                and constructed["selectorCoefficients"] == ["1", "-1"]
                and constructed["nativeResultStillFailed"] is True
                and Fraction(constructed["compensationExact"]) ==
                Fraction(original["compensationExact"]) == 0, "frozen selector and reference")
        left, right = map(sample, original["decodedNativeSamples"])
        require(left[0] != right[0] and left[1][1] == right[1][1] and left[2] == right[2]
                and Fraction(constructed["stepExact"]) == left[2]
                and constructed["observedSignificands"] == [left[1][0], right[1][0]],
                "same observed exponent and decoded samples")
        historical_cases.add(key[0])
        for address, code, _ in (left, right):
            require(addresses.setdefault(address, code) == code, "shared sample changed")
        actual = (left[1][0] - right[1][0]) * left[2]
        radius = abs(reference) / 20
        require(actual == Fraction(original["nativeCompensatedExact"]) ==
                Fraction(constructed["originalNativeExact"]) and abs(actual - reference) > radius,
                "historical failure remains")
        span = MAX_CODE - MIN_CODE
        lo = max(-span, -((radius - reference) // left[2]))
        hi = min(span, (reference + radius) // left[2])
        if lo > hi:
            require(constructed.get("counterfactualWitness") is None, "empty interval")
            excluded += 1
            continue
        require(constructed["admissibleIntegerCodesBounded"] == [lo, hi], "integer interval")
        a, b = left[0], right[0]
        rows.append((a, b, lo, hi) if a < b else (b, a, -hi, -lo))

    require(len(rows) == 407 and excluded == 173, "complete known partition")
    constraint_sizes = Counter()
    failed_components = Counter()
    passed = Counter()
    all_components = list(components(rows))
    for nodes, constraints in all_components:
        constraint_sizes[len(constraints)] += 1
        for budget in (0, 1, 2, 3, None):
            if solve(nodes, constraints, addresses, budget):
                label = str(budget) if budget is not None else "same-exponent"
                passed[label] += 1
                continue
            if budget is None:
                failed_components[len(constraints)] += 1
    pair_intervals = defaultdict(list)
    for a, b, lo, hi in rows:
        pair_intervals[a, b].append((lo, hi))
    intersections = [
        (len(intervals), max(lo for lo, _ in intervals), min(hi for _, hi in intervals))
        for intervals in pair_intervals.values()
    ]
    # Independent closed-form check for the observed disjoint-pair topology.
    require(all(len(nodes) == 2 for nodes, _ in all_components), "expected disjoint pairs")
    closed_form = Counter()
    for (a,b), intervals in pair_intervals.items():
        lo = max(low for low, _ in intervals)
        hi = min(high for _, high in intervals)
        for budget in (0, 1, 2, 3, None):
            width = MAX_CODE - MIN_CODE if budget is None else budget
            a0, b0 = addresses[a][0], addresses[b][0]
            smallest = max(MIN_CODE, a0-width) - min(MAX_CODE, b0+width)
            largest = min(MAX_CODE, a0+width) - max(MIN_CODE, b0-width)
            if max(lo, smallest) <= min(hi, largest):
                closed_form[str(budget) if budget is not None else "same-exponent"] += 1
    require(passed == closed_form, "disjoint pair interval cross-check")

    conflicts = sorted((n, lo-hi) for n, lo, hi in intersections if lo > hi)
    require(passed["0"] == 0 and sum(failed_components.values()) + passed["same-exponent"] ==
            len(all_components), "component accounting")
    return dict(historicalFailures=580, casesContainingFailures=len(historical_cases),
                individuallyImpossible=excluded, individuallyFeasible=len(rows),
                uniqueNativeSampleAddresses=len(addresses), feasibleSubsetDistinctPairs=len(pair_intervals),
                feasibleSubsetDistinctSamples=len({x for row in rows for x in row[:2]}),
                groups=len(all_components), groupSizeByConstraintCount=dict(constraint_sizes),
                simultaneouslyFeasibleGroupsByUlpBudget={str(k): passed[str(k)] for k in range(4)},
                groupsFeasibleWithinObservedExponent=passed["same-exponent"],
                inconsistentGroupsByConstraintCount=dict(failed_components),
                sharedPairConflicts=[dict(constraints=n, integerGap=gap) for n, gap in conflicts],
                all407SimultaneouslyFeasible=not failed_components,
                allHistoricalFailuresUnchanged=True, newNativeRuns=0, scientificClosures=0)


def main():
    protocol = json.loads(Path(__file__).with_name("protocollo.json").read_bytes())
    self_check()
    reports = []
    for info in protocol["inputs"]:
        raw = (Path(sys.argv[1]) / info["relativePath"]).read_bytes()
        require(sha256(raw).hexdigest() == info["sha256"], "pinned input")
        reports.append(json.loads(raw))
    result = audit(*reports)
    result.update(schema="BKL046_PRIMARY2048_SHARED_NATIVE_SAMPLES_FEASIBILITY_V1",
                  protocolSha256=sha256(Path(__file__).with_name("protocollo.json").read_bytes()).hexdigest())
    output = json.dumps(result, indent=2, sort_keys=True) + "\n"
    with Path(sys.argv[2]).open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(output)
    print(output, end="")


if __name__ == "__main__":
    main()
