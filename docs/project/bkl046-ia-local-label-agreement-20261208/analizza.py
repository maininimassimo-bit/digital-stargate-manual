"""Count agreement and explicit errors using fixed historical local model replies."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

LABELS = {"YES", "NO", "UNKNOWN"}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def exact(path, sha):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == sha, path.name)
    return json.loads(raw)


def lookup(data, keys):
    for key in keys:
        if not isinstance(data, dict) or key not in data:
            return None
        data = data[key]
    return data


def truth(left, operator, right):
    require(operator in (">", "=="), "Operator")
    if left is None or right is None:
        return "UNKNOWN"
    if operator == ">":
        require(type(left) is type(right) is int, "Exact integer relation")
        return "YES" if left > right else "NO"
    require(type(left) in (bool, int) and type(right) in (bool, int), "Equality domain")
    return "YES" if type(left) is type(right) and left == right else "NO"


def select(values, rule):
    require(bool(values) and set(values) <= LABELS, "Vote domain")
    tally = Counter(values)
    if rule == "unanimous":
        return values[0] if len(tally) == 1 else "UNKNOWN"
    require(rule == "majority", "Vote policy")
    return next((label for label in ("YES", "NO") if tally[label] * 2 > len(values)), "UNKNOWN")


def index_replies(report, expected, seeds, arms, guarded):
    result = {}
    for row in report["replies"]:
        case = row["case"]
        key = case, row["arm"], row["seed"]
        label, left, right = expected[case]
        require(key not in result and row["expected"] == label and
                type(row["left"]) is type(left) and row["left"] == left and
                type(row["right"]) is type(right) and row["right"] == right, ("Binding", key))
        require(row["decision"] in LABELS, ("Decision", key))
        if guarded:
            origin = "MISSING_OPERAND_GUARD" if label == "UNKNOWN" else "LOCAL_MODEL"
            require(row["origin"] == origin and (origin != "MISSING_OPERAND_GUARD" or
                    row["decision"] == "UNKNOWN"), ("Guard", key))
        result[key] = row
    require(result.keys() == {(case, arm, seed) for case in expected for arm in arms for seed in seeds},
            "Reply coverage")
    return result


def main(root):
    plan = exact(root / "protocollo.json", "e35b48cc0ba23663049f0beaed1d333a0861493e380e814afcfba9bb4e6c9d5c")
    sources = root / "fonti"
    historic = {key: exact(sources / (key + ".json"), digest)
                for key, digest in plan["historicalPins"].items()}
    baseline = historic["protocollo-relazione"]
    evidence = {key: exact(sources / (key + ".json"), digest)
                for key, digest in baseline["pins"].items()}
    expected = {}
    for case, source, segments, operator, right in baseline["cases"]:
        left = lookup(evidence[source], segments)
        require(case not in expected, case)
        expected[case] = truth(left, operator, right), left, right
    require(Counter(row[0] for row in expected.values()) == {"YES": 4, "NO": 4, "UNKNOWN": 4},
            "Case coverage")

    arms, seeds = plan["arms"], baseline["seeds"]
    unguarded, primary, candidate = [index_replies(historic[key], expected, seeds, arms, guarded)
                                     for key, guarded in (("senza-guardia", False),
                                         ("modello-15", True), ("modello-05", True))]
    for key, base in unguarded.items():
        first, second = primary[key], candidate[key]
        require(base["promptSha256"] == first["promptSha256"] == second["promptSha256"],
                ("Prompt identity", key))
        if expected[key[0]][0] != "UNKNOWN":
            require(base["decision"] == first["decision"], ("Historical guard scope", key))

    def labels(dataset, case):
        return [dataset[case, arm, seed]["decision"] for arm in arms for seed in seeds]

    results = {}
    for case, (label, _, _) in expected.items():
        before, single, other = (labels(source, case) for source in (unguarded, primary, candidate))
        votes = [before, single, single, single + other, single + other]
        decisions = {name: select(vote, name.rsplit("_", 1)[-1])
                     for name, vote in zip(plan["rules"], votes, strict=True)}
        results[case] = dict(expected=label, decisions=decisions,
                             voteCounts=[dict(Counter(group)) for group in (before, single, other)])
    summary = {}
    for rule in plan["rules"]:
        pairs = [(row["expected"], row["decisions"][rule]) for row in results.values()]
        summary[rule] = dict(
            correct=sum(a == b for a, b in pairs),
            correctExplicit=sum(a == b and a != "UNKNOWN" for a, b in pairs),
            wrongExplicit=sum(a != b and b != "UNKNOWN" for a, b in pairs),
            wrongExplicitWithMissingOperand=sum(a == "UNKNOWN" and b != "UNKNOWN" for a, b in pairs),
            abstentionsOnDecidable=sum(a != "UNKNOWN" and b == "UNKNOWN" for a, b in pairs))
    require(truth(0, "==", False) == "NO" and truth(False, "==", False) == "YES" and
            truth(0, ">", None) == "UNKNOWN" and select(["YES", "NO"], "majority") == "UNKNOWN",
            "Boundary controls")
    print(json.dumps(dict(schema="BKL046_LOCAL_LABEL_AGREEMENT_AUDIT_V1", cases=results,
                          caseCount=12, historicalReports=3, comparedLabels=216,
                          summary=summary, independentConfirmatoryUnits=0,
                          actionsAuthorized=0, newModelCalls=0, nativeExecutions=0),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
