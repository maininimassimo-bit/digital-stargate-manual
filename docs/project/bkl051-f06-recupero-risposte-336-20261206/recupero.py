"""Measure the benefit of recovering one missing connected-block response."""
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys

ENGINE = "19d1dcb81b072ff4633bca253b4c2b3654131e29c3f284f4cd997bad003999c3"


def load(path, digest):
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Different source pin: {path.name}")
    return runpy.run_path(str(path))


def analyze(connected, initial, selection, core, weights, engine):
    labels, cells = map(list, zip(*connected, strict=True))
    complete = weights["weigh"](connected, initial, [], selection, core)
    design = selection["design"](cells, core["CELLS"], initial)
    rows = [row + [int(i >= 20)] for i, row in enumerate(design)]
    covariance, _ = engine["residual_covariance"](rows, core["solve"])
    terms = {
        label: (Fraction(t["variancePerUnitNoise"]),
                [Fraction(t["weights"][b]) for b in labels])
        for label, t in complete["terms"].items()
    }

    def check(excluded):
        lost, maximum = [], Fraction(1)
        for label, (variance, w) in terms.items():
            extra = engine["excess"](covariance, excluded, w)
            if extra is None:
                lost.append(label)
            else:
                maximum = max(maximum, (variance + extra) / variance)
        return len(lost), maximum, lost

    singles = {i: check((i,)) for i in range(len(labels))}
    if any(v[0] for v in singles.values()):
        raise ValueError("A single missing block loses a contrast")
    worst_unrecovered = Fraction(1)
    worst_best = Fraction(1)
    worst_either = Fraction(1)
    pairs_with_loss = []
    worst_pair = None
    for i, j in combinations(range(len(labels)), 2):
        missing, rate, lost = check((i, j))
        worst_unrecovered = max(worst_unrecovered, rate)
        recover, remaining = (i, j) if singles[j] <= singles[i] else (j, i)
        factor = singles[remaining][1]
        if factor > worst_best:
            worst_best, worst_pair = factor, (recover, remaining)
        worst_either = max(worst_either, singles[i][1], singles[j][1])
        if missing:
            pairs_with_loss.append(dict(
                missingBlocks=[labels[i], labels[j]], lostContrasts=lost,
                recoverFirst=labels[recover],
                factorsAfterRecoveringEither={
                    labels[i]: float(singles[j][1]), labels[j]: float(singles[i][1])
                },
            ))
    verify_indices = set(worst_pair or ())
    for case in pairs_with_loss:
        verify_indices.update(labels.index(name) for name in case["missingBlocks"])
    for index in verify_indices:
        verdict = weights["weigh"](connected, initial, [labels[index]], selection, core)
        direct = max(Fraction(v["variancePerUnitNoise"]) / terms[k][0]
                     for k, v in verdict["terms"].items() if v["estimable"])
        if direct != singles[index][1] or not all(v["estimable"] for v in verdict["terms"].values()):
            raise ValueError("Independent direct fit differs")
    return dict(pairs=276, lossCases=pairs_with_loss,
                worstFiniteBeforeRecovery=float(worst_unrecovered),
                worstAfterBestRecovery=float(worst_best),
                worstAfterEitherRecovery=float(worst_either),
                worstBestRecovery=[labels[i] for i in worst_pair] if worst_pair else [],
                directRefits=len(verify_indices))


def main(root, output):
    engine = load(root / "BKL051-F06-contrasti-tempo-esclusioni-336-20261206" / "esclusioni.py", ENGINE)
    weights = load(root / "BKL051-F06-pesi-contrasti-336-20261205" / "pesi.py", engine["WEIGHTS"])
    clock = load(root / "BKL051-F06-proiezione-deriva-temporale-336-20261206" / "proietta-deriva.py", engine["CLOCK"])
    roster, select, core = weights["load"](root)
    results = []
    for session in (1, 2):
        connected = weights["connected"](roster, session)
        labels = [label for label, _ in connected]
        signals, _ = clock["responses"](labels, clock["synthetic_times"](roster, session))
        for initial in (False, True):
            models = {}
            time_terms = {
                "unadjusted": (),
                "withinBlockQuadratic": (engine["TIME"][2],),
                "allThreeTimeTerms": engine["TIME"],
            }
            for name, selected in time_terms.items():
                def design(seq, ref, first):
                    return [row + [signals[k][i] for k in selected]
                            for i, row in enumerate(select["design"](seq, ref, first))]
                models[name] = analyze(connected, initial, dict(select, design=design),
                                       core, weights, engine)
            results.append(dict(session=session, firstBlockIndicator=initial, models=models))
    result = dict(schema="BKL051_F06_MISSING_RESPONSE_RECOVERY_V1",
                  frozenRosterSha256=weights["ROSTER_PIN"], syntheticClock=True,
                  recoveryAssumedExactOriginalResponse=True, reacquisitionValidated=False,
                  productionQualified=False, sessions=results)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
