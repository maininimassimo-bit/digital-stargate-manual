from argparse import ArgumentParser
import csv
from hashlib import sha256
from io import StringIO
from itertools import permutations
import json
from pathlib import Path
import runpy


ORDER_DIR = "BKL051-F06-ordine-doppie-esclusioni-20261205"
ORDER_PINS = {
    "verifica.py": "fef22101c7038ea404bf79cb7ac47fad3c64d97427000bb1b9672dac7efb6758",
    "riscontro-a.json": "d032a5c5dd7ebc17652fc7e68099c10e2cce0ae6b5a5bb236d9e52cc8d8d4b07",
}


def evaluate(session, source, order, audit, selection, core, prior_result):
    seq, _ = audit["design_input"](source, session)
    assert len(seq) == 20
    current = prior_result["sessions"][session-1]["current"]
    assert current["supplementOrder"] == [list(cell) for cell in seq[16:]]
    references = []
    main = order["model_terms"]
    for index, initial in enumerate((False, True)):
        residual, terms = main(seq, initial, selection, core)
        reference = {key: variance for key, (_, variance) in terms.items()}
        old = order["scores"](residual, terms, reference, audit["variance_add"])
        assert order["describe"](seq[16:], [old], True)["models"][0] == current["models"][index]
        references.append(reference)
    declared = set(core["CELLS"]) - set(seq[16:])
    assert len(declared) == 4

    def extended(cells, reference, initial):
        rows = selection["design"](cells, reference, initial)
        assert len(rows) == 24
        return [row+[int(index >= 20)] for index, row in enumerate(rows)]

    extended_selection = {**selection, "design": extended}
    candidates = []
    ranks_lost = 0
    for extra in permutations(sorted(declared)):
        if selection["prior_duration"](extra[0]) != seq[-1][2] or extra[-1][2] != seq[-1][2]:
            continue
        profiles, dfs = [], []
        for index, initial in enumerate((False, True)):
            new = seq + list(extra)
            try:
                residual, terms = main(new, initial, extended_selection, core)
            except StopIteration:
                ranks_lost += 1
                break
            dfs.append(int(sum(residual[i][i] for i in range(len(new)))))
            profiles.append(order["scores"](residual, terms, references[index], audit["variance_add"]))
        else:
            assert dfs == [6, 5]
            candidates.append((extra, profiles, order["summary_score"](profiles), dfs))
    assert len(candidates) + ranks_lost == 6

    def item(entry):
        extra, profiles, _, df = entry
        result = order["describe"](extra, profiles, False)
        result.pop("sameSupplementTreatments")
        result["residualDfByModel"] = df
        return result

    best = min(candidates, key=lambda row: (row[2][:3], row[2][5], row[2][4], row[2][3], row[0]))
    frontier = [entry for entry in candidates if not any(order["dominates"](other[2], entry[2])
                                                        for other in candidates)]
    return {"session": session, "originalConnectedBlocks": 20, "extendedConnectedBlocks": 24,
            "originalTotalPoses": 144, "extendedTotalPoses": 168,
            "heldTreatments": seq[16:], "requiredPreviousAndFinalDuration": seq[-1][2],
            "complementaryTreatments": sorted(declared), "admissibleOrders": len(candidates),
            "rankDeficientOrders": ranks_lost, "originalModels": current["models"],
            "smallestLossCountsThenVariance": item(best),
            "frontier": [item(entry) for entry in frontier],
            "allOrders": [item(entry) for entry in candidates]}


def main():
    parser = ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    base = args.root / ORDER_DIR
    for name, digest in ORDER_PINS.items():
        assert sha256((base / name).read_bytes()).hexdigest() == digest
    order = runpy.run_path(str(base / "verifica.py"))
    prior_result = json.loads((base / "riscontro-a.json").read_bytes())
    audit_dir = args.root / order["AUDIT"]
    order["pinned"](audit_dir / "verifica.py", order["PINS"]["verifica.py"])
    audit = runpy.run_path(str(audit_dir / "verifica.py"))
    selection_path = f'{audit["PRIOR"]}/seleziona.py'
    order["pinned"](args.root / selection_path, audit["PINS"][selection_path])
    selection = runpy.run_path(str(args.root / selection_path))
    prior_path = selection["PRIOR"]
    order["pinned"](prior_path, selection["PRIOR_PIN"])
    previous = runpy.run_path(str(prior_path))
    previous["pinned"](previous["MODEL"], previous["MODEL_PIN"])
    core = runpy.run_path(str(previous["MODEL"]))["core"]
    csv_source = f'{audit["CURRENT"]}/candidata-a.csv'
    raw = order["pinned"](args.root / csv_source, audit["PINS"][csv_source])
    rows = list(csv.DictReader(StringIO(raw.decode())))
    results = [evaluate(number, rows, order, audit, selection, core, prior_result) for number in (1, 2)]
    report = {"inputPins": ORDER_PINS, "varianceDenominator": "same contrast in complete 288-pose minimax variant",
              "oneExtraFixedEffectForNewQuartet": True, "posesAdded": 48,
              "onlyAnalyticalDesign": True, "noiseMeasured": False, "admissionRequested": False,
              "sessions": results}
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(report, indent=2, sort_keys=True), file=out)


if __name__ == "__main__":
    main()
