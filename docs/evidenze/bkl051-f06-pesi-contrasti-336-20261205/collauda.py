from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys


root, out = map(Path, sys.argv[1:])
here = Path(__file__).parent
tool = runpy.run_path(str(here / "pesi.py"))
order_dir = root / "BKL051-F06-ordine-doppie-esclusioni-20261205"
order_path = order_dir / "verifica.py"
tool["checked"](order_path, "fef22101c7038ea404bf79cb7ac47fad3c64d97427000bb1b9672dac7efb6758")
order = runpy.run_path(str(order_path))
audit_path = root / order["AUDIT"] / "verifica.py"
tool["checked"](audit_path, order["PINS"]["verifica.py"])
audit = runpy.run_path(str(audit_path))
roster, selection, core = tool["load"](root)
reports = []


def model(cells, reference, initial):
    return [row+[int(index >= 20)]
            for index, row in enumerate(selection["design"](cells, reference, initial))]


extended = {**selection, "design": model}
for session in (1, 2):
    blocks = tool["connected"](roster, session)
    names, cells = map(list, zip(*blocks, strict=True))
    for initial in (False, True):
        base = tool["weigh"](blocks, initial, [], selection, core)
        matrix = model(cells, core["CELLS"], initial)
        beta = [Fraction(index+1, 13) for index in range(len(matrix[0]))]
        response = dict(zip(names, (core["dot"](row, beta) for row in matrix), strict=True))
        residual, terms = order["model_terms"](cells, initial, extended, core)
        triples = []
        singular = []
        for i,j in combinations(range(len(names)), 2):
            for label, (weights, variance) in terms.items():
                increase = audit["variance_add"](residual[i][i], residual[i][j], residual[j][j],
                                                 weights[i], weights[j])
                if increase is None:
                    singular.append((i,j))
                else:
                    triples.append((variance+increase,label,i,j))
        worst = max(triples)
        fixtures = [[], [names[0]], [names[worst[2]], names[worst[3]]]]
        if singular:
            i,j = singular[0]
            fixtures.append([names[i], names[j]])
        for excluded in fixtures:
            direct = tool["weigh"](blocks, initial, excluded, selection, core)
            blocked = []
            for label, low, high in core["cells"]():
                key = "/".join(map(str,label))
                measured = direct["terms"][key]
                weights, variance = terms[label]
                if len(excluded) == 2:
                    i,j = [names.index(name) for name in excluded]
                    expected = audit["variance_add"](residual[i][i], residual[i][j], residual[j][j],
                                                     weights[i], weights[j])
                elif excluded:
                    denominator = residual[0][0]
                    expected = weights[0]**2/denominator if denominator else (None if weights[0] else Fraction())
                else:
                    expected = Fraction()
                assert measured["estimable"] is (expected is not None)
                if expected is None:
                    blocked.append(key)
                    continue
                assert Fraction(measured["variancePerUnitNoise"]) == variance+expected
                target = [0]*8 + [int(high==c)-int(low==c) for c in core["CELLS"][1:]]
                target += [0]*(len(beta)-len(target))
                effect = sum(Fraction(w)*response[name] for name,w in measured["weights"].items())
                assert effect == core["dot"](target,beta)
            reports.append({"session": session, "firstBlockIndicator": initial, "excluded": excluded,
                            "nonEstimable": blocked, "residualDf": direct["residualDf"]})
        for malformed in ([names[0], names[0]], ["foreign"], names[:3]):
            try:
                tool["weigh"](blocks, initial, malformed, selection, core)
            except ValueError as exc:
                assert str(exc) == "Response exclusion scope differs"
            else:
                raise AssertionError("Wrong omission accepted")

report = {"synthetic": True, "fitCases": reports, "rejectedExclusionRequests": 12,
          "exactModelEffectsRecovered": True, "covarianceVerifiedByIndependentFormula": True,
          "scientificClosure": False, "admissionRequested": False}
with out.open("x", encoding="utf-8", newline="\n") as file:
    print(json.dumps(report,indent=2,sort_keys=True),file=file)
