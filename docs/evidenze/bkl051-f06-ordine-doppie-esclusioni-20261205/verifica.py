from argparse import ArgumentParser
import csv
from hashlib import sha256
from io import StringIO
from itertools import combinations, permutations
import json
from pathlib import Path
import runpy


AUDIT = "BKL051-F06-doppie-esclusioni-minimax-20261205"
PINS = {
    "verifica.py": "f034235098affdcbb7ca9ecae377d4cbfed62b8920b03023e3454ec869c02866",
    "riscontro-a.json": "3ce0592c4d32a7cdad476ad3a9474c14bc41c1e7d0898f2eb6e3e6d6198abe22",
}


def pinned(path, digest):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == digest, path.name
    return data


def model_terms(sequence, initial, selection, core):
    dot, solve = core["dot"], core["solve"]
    matrix = selection["design"](sequence, core["CELLS"], initial)
    columns = list(zip(*matrix, strict=True))
    gram = [[dot(a, b) for b in columns] for a in columns]
    coefficients = [solve(gram, row) for row in matrix]
    residual = [[int(index == other)-dot(row, theta) for other, theta in enumerate(coefficients)]
                for index, row in enumerate(matrix)]
    assert sum(residual[i][i] for i in range(len(matrix))) == len(matrix)-len(columns)
    terms = {}
    for label, low, high in core["cells"]():
        target = [0]*8 + [int(high == c)-int(low == c) for c in core["CELLS"][1:]]
        target += [0]*(len(columns)-len(target))
        beta = solve(gram, target)
        weights = [dot(row, beta) for row in matrix]
        terms[label] = (weights, dot(weights, weights))
    return residual, terms


def scores(residual, terms, reference, add):
    n = len(residual)
    full = max(variance/reference[key] for key, (_, variance) in terms.items())
    single, double, double_own = [], [], []
    lost_single = lost_pairs = lost_contrasts = 0
    for i in range(n):
        diag = residual[i][i]
        impossible = False
        for key, (weights, variance) in terms.items():
            w = weights[i]
            if diag:
                single.append((variance+w*w/diag)/reference[key])
            elif w:
                impossible = True
            else:
                single.append(variance/reference[key])
        lost_single += impossible
    for i, j in combinations(range(n), 2):
        missing = 0
        for key, (weights, variance) in terms.items():
            increase = add(residual[i][i], residual[i][j], residual[j][j], weights[i], weights[j])
            if increase is None:
                missing += 1
            else:
                double.append((variance+increase)/reference[key])
                double_own.append((variance+increase)/variance)
        lost_pairs += bool(missing)
        lost_contrasts += missing
    return (lost_single, lost_pairs, lost_contrasts, full, max(single), max(double), max(double_own))


def describe(extra, profiles, same):
    keys = ("singleLostCases", "doubleLostCases", "doubleLostContrastCases",
            "worstFull", "worstSingle", "worstDouble", "worstDoubleOwnBaseline")
    return {"supplementOrder": extra, "sameSupplementTreatments": same,
            "models": [{key: value if isinstance(value, int) else str(value)
                        for key, value in zip(keys, values, strict=True)} for values in profiles]}


def summary_score(profiles):
    return (sum(p[0] for p in profiles), sum(p[1] for p in profiles), sum(p[2] for p in profiles),
            max(p[3] for p in profiles), max(p[4] for p in profiles), max(p[5] for p in profiles))


def dominates(a, b):
    return a != b and all(x <= y for x, y in zip(a, b, strict=True))


def sweep(number, current_rows, previous_rows, selection, core, prior_result, audit):
    current, _ = audit["design_input"](current_rows, number)
    previous, _ = audit["design_input"](previous_rows, number)
    fixed, current_extra, previous_extra = current[:16], tuple(current[16:]), tuple(previous[16:])
    assert fixed == previous[:16]
    references = [{key: variance for key, (_, variance) in model_terms(current, initial, selection, core)[1].items()}
                  for initial in (False, True)]
    candidates = []
    for parity in (0, 1):
        half = tuple(cell for idx, cell in enumerate(core["CELLS"]) if idx.bit_count() % 2 == parity)
        for extra in permutations(half):
            if selection["prior_duration"](extra[0]) != fixed[-1][2] or extra[-1][2] != fixed[-1][2]:
                continue
            profiles = [scores(*model_terms(fixed+list(extra), initial, selection, core), references[index],
                               audit["variance_add"])
                        for index, initial in enumerate((False, True))]
            candidates.append((extra, profiles, summary_score(profiles)))
    assert len(candidates) == 12
    current_profiles, = [v for k, v, s in candidates if k == current_extra]
    previous_profiles, = [v for k, v, s in candidates if k == previous_extra]
    for key, profiles in (("minimax", current_profiles), ("precedente", previous_profiles)):
        for mode, measured in zip((False, True), profiles, strict=True):
            original, = [row for row in prior_result["variants"][key]
                         if row["session"] == number and row["firstBlockIndicator"] == mode]
            assert measured[1] == original["pairsWithUnidentifiableContrast"]
            assert measured[2] == original["unidentifiablePairContrastCases"]
            assert str(measured[6]) == original["worstFiniteRatio"]
    frontier = [entry for entry in candidates if not any(dominates(other[2], entry[2]) for other in candidates)]
    same = [entry for entry in candidates if set(entry[0]) == set(current_extra)]
    baseline = summary_score(current_profiles)
    # This alternative is a diagnostic: minimize the finite double-exclusion variance
    # without increasing any of the three identifiability counts.
    admissible = [entry for entry in candidates if all(a <= b for a,b in zip(entry[2][:3], baseline[:3], strict=True))]
    keep = lambda entries: min(entries, key=lambda row: (row[2][5], row[2][4], row[2][3], row[2][:3], row[0]))
    choice = keep(admissible)
    same_choice = keep([entry for entry in admissible if set(entry[0]) == set(current_extra)])
    serialize = lambda entry: describe(entry[0], entry[1], set(entry[0]) == set(current_extra))
    return {"session": number, "current": describe(current_extra, current_profiles, True),
            "previous": describe(previous_extra, previous_profiles, set(previous_extra) == set(current_extra)),
            "ordersWithSameTreatments": len(same),
            "boundaryPreservingOrders": len(candidates),
            "lowestDoubleRiskWithinIdentifiabilityCounts": serialize(choice),
            "lowestDoubleRiskWithSameTreatments": serialize(same_choice),
            "ordersDominatingCurrent": sum(dominates(entry[2], baseline) for entry in candidates),
            "frontier": [serialize(entry) for entry in frontier],
            "allOrders": [serialize(entry) for entry in candidates]}


def main():
    parser = ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    audit_dir = args.root / AUDIT
    pinned(audit_dir / "verifica.py", PINS["verifica.py"])
    audit = runpy.run_path(str(audit_dir / "verifica.py"))
    prior_result = json.loads(pinned(audit_dir / "riscontro-a.json", PINS["riscontro-a.json"]))
    inputs = {path: pinned(args.root / path, digest) for path, digest in audit["PINS"].items()}
    selection = runpy.run_path(str(args.root / audit["PRIOR"] / "seleziona.py"))
    source = selection["PRIOR"]
    pinned(source, selection["PRIOR_PIN"])
    previous = runpy.run_path(str(source))
    previous["pinned"](previous["MODEL"], previous["MODEL_PIN"])
    core = runpy.run_path(str(previous["MODEL"]))["core"]
    read_rows = lambda name: list(csv.DictReader(StringIO(inputs[name].decode())))
    current = read_rows(f'{audit["CURRENT"]}/candidata-a.csv')
    older = read_rows(f'{audit["PRIOR"]}/candidata.csv')
    report = {"proofInputs": PINS, "varianceDenominator": "same contrast in complete minimax variant",
              "reviewAlternativesOnly": True, "noiseMeasured": False, "admissionRequested": False,
              "sessions": [sweep(n, current, older, selection, core, prior_result, audit) for n in (1, 2)]}
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(report, indent=2, sort_keys=True), file=out)


if __name__ == "__main__":
    main()
