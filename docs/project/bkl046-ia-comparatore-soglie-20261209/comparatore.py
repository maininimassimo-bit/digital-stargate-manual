"""Executable reference for the frozen integer threshold rule."""
from collections import Counter
from hashlib import sha256
from itertools import permutations, product
import json
from pathlib import Path
import sys


NAMES = ("aggregate", "block A", "block B")


def decide(fields):
    """Check all required records before returning the decision and reasons."""
    if type(fields) is not list or len(fields) != len(NAMES):
        raise ValueError("Expected three evidence rows")
    observed = {}
    for row in fields:
        if type(row) is not dict or set(row) != {"datum", "value", "minimum"}:
            raise ValueError("Unexpected evidence fields")
        name, value, minimum = row["datum"], row["value"], row["minimum"]
        if type(name) is not str or name not in NAMES or name in observed:
            raise ValueError("Unexpected or duplicate datum")
        if type(minimum) is not int or (value is not None and type(value) is not int):
            raise ValueError("Expected exact integers or an explicit null value")
        observed[name] = (value, minimum)
    missing = []
    below = []
    for name in NAMES:
        value, minimum = observed[name]
        if value is None:
            missing.append(name)
        elif value < minimum:
            below.append(name)
    decision = "REJECT" if below else "ABSTAIN" if missing else "ACCEPT"
    return {"decision": decision, "below": below, "missing": missing}


def frozen_json(path, expected):
    content = path.read_bytes()
    if sha256(content).hexdigest() != expected:
        raise ValueError(f"Frozen source differs: {path.name}")
    return json.loads(content)


def verify(base):
    plan = frozen_json(base / "piano.json", "5666b851fef43b0596c3944784efd3318e093ecdf75f5360d8f3d5e0188ad3a6")
    oracle = frozen_json(base / "oracolo.json", "8220b75c120a0e3f45884b58db836b286f62725d957ec7d3c8cbe9a92fcd9fae")
    if len(plan["units"]) != 18 or {row["id"] for row in plan["units"]} != set(oracle):
        raise ValueError("Unexpected frozen cases")
    for unit in plan["units"]:
        for order in permutations(unit["fields"]):
            if decide(list(order))["decision"] != oracle[unit["id"]]["expected"]:
                raise ValueError(f"Frozen decision differs: {unit['id']}")

    # The reference truth table assigns fail=0, missing=1 and pass=2.
    # Both equality and above carry pass rank, and the weakest rank prevails.
    thresholds = (-5, 0, 100)
    ranks = {"below": 0, "missing": 1, "equal": 2, "above": 2}
    counts = Counter()
    for states in product(ranks, repeat=3):
        rows = [
            {"datum": name, "minimum": m,
             "value": {"below": m - 1, "missing": None, "equal": m, "above": m + 1}[state]}
            for name, m, state in zip(NAMES, thresholds, states, strict=True)
        ]
        expected = {
            "decision": ("REJECT", "ABSTAIN", "ACCEPT")[min(ranks[state] for state in states)],
            "below": [name for name, state in zip(NAMES, states, strict=True) if state == "below"],
            "missing": [name for name, state in zip(NAMES, states, strict=True) if state == "missing"],
        }
        for order in permutations(rows):
            if decide(list(order)) != expected:
                raise ValueError(f"Truth-table mismatch: {states}")
        counts[expected["decision"]] += 1
    if dict(counts) != {"REJECT": 37, "ABSTAIN": 19, "ACCEPT": 8}:
        raise ValueError("Incomplete truth-table coverage")
    invalid = (
        rows[:-1], rows + rows[:1], rows[:2] + rows[:1],
        [dict(rows[0], datum="unknown"), *rows[1:]],
        [dict(rows[0], value=True), *rows[1:]],
        [dict(rows[0], value=float("nan")), *rows[1:]],
        [dict(rows[0], minimum=None), *rows[1:]],
        [dict(rows[0], value="0"), *rows[1:]],
        [dict(rows[0], metadata="unreviewed"), *rows[1:]],
        [{"datum": NAMES[0], "minimum": 0}, *rows[1:]],
    )
    for sample in invalid:
        try:
            decide(sample)
        except ValueError:
            continue
        raise ValueError("Invalid input accepted")
    return {"schema": "BKL046_THRESHOLD_REFERENCE_VERIFICATION_V1",
            "frozenCases": 18, "frozenPermutationsVerified": 108,
            "stateCombinations": 64, "truthTablePermutationsVerified": 384,
            "truthTableDecisions": dict(counts), "invalidInputsRejected": len(invalid),
            "nativeExecutions": 0, "physicalConfirmatoryUnits": 0, "scientificClosures": 0}


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1])), sort_keys=True))