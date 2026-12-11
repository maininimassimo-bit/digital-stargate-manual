"""Measure real ZTF differential contrasts in independent reference-ranked M20 regions."""
import ast
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def frozen_reference(path, args, pin, digest):
    driver = path / "misura.py"
    source = pinned(driver, digest).decode("utf-8")
    scope = {"__file__": str(driver), "__name__": "vphas_reference"}
    prior = sys.argv
    try:
        sys.argv = [str(driver), *map(str, args), pin]
        exec(compile(source[:source.index("\nrule_results = ")], str(driver), "exec"), scope)
    finally:
        sys.argv = prior
    return scope


def native_function(file, digest, name, np):
    source = pinned(file, digest)
    node, = [node for node in ast.parse(source).body
             if isinstance(node, ast.FunctionDef) and node.name == name]
    env = {"np": np}
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(file), "exec"), env)
    return env[name]


def choose(np, ranking, sector, original, centres):
    result = []
    for k in range(4):
        for origin in (True, False):
            cohort = sorted((i for i in ranking if sector[i] == k and bool(original[i]) == origin),
                            key=lambda i: (ranking[i], *centres[i].tolist()))
            count = len(cohort) // 4
            if count == 0:
                continue
            ends = [(float(np.linalg.norm(centres[hi] - centres[lo])), hi, lo)
                    for hi in cohort[-count:] for lo in cohort[:count] if ranking[hi] > ranking[lo]]
            used = set()
            for gap, hi, lo in sorted(ends):
                if gap > 768:
                    break
                if hi in used or lo in used:
                    continue
                used.update((hi, lo))
                result.append(dict(bright=hi, faint=lo, separationPx=gap, sector=k,
                                   referenceGroup="primary" if origin else "complementary"))
    return result


def main(h, transfer, cygnus, wide, masks, prediction, protection, shassa, vphas,
         preceding, reference, joint, robust, runtime, output):
    root = Path(__file__).parent
    authority = "6ad13a67b633fe57ae0e8c9fde4c508f069682cc5154d07625fb27b739f201bc"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    prior_reference = json.loads(pinned(reference / "riscontro.json", plan["referenceReceipt"]))
    prior_joint = json.loads(pinned(joint / "riscontro.json", plan["jointReceipt"]))
    scope = frozen_reference(reference, (h, transfer, cygnus, wide, masks, prediction, protection, shassa,
                                         vphas, preceding, runtime, output), plan["referenceAcquisition"],
                             plan["referenceEngine"])
    np, pred = scope["np"], scope["pred"]
    primary, union, centres = (scope[name] for name in ("primary", "union", "centres"))
    sectors, design = pred["sector"], pred["models_design"]["affine"]
    if int(union.sum()) != prior_reference["unionRankableCells"] or scope["sectors"] != prior_reference["unionRankableSectors"]:
        raise ValueError("Reference support differs from frozen validation")
    pixels = [region["values"] * pred["scales"][:, None] for region in pred["regions"]]
    if len(pixels) != len(centres) or len(pixels) != prior_joint["cells"]:
        raise ValueError("ZTF support differs")
    pairs = list(combinations(range(4), 2))
    if [[pred["nights"][i], pred["nights"][j]] for i, j in pairs] != prior_joint["visitPairs"]:
        raise ValueError("ZTF visit order differs")
    incidence = np.zeros((len(pairs), 4))
    for k, (i, j) in enumerate(pairs):
        incidence[k, i], incidence[k, j] = -1, 1
    constraints = np.vstack((np.eye(3), -np.ones((1, 3))))
    operator = incidence @ constraints
    visits = np.stack([np.median(array, axis=1) for array in pixels], axis=1)
    contrasts = np.array([[np.median(array[j] - array[i]) for array in pixels] for i, j in pairs])
    robust_fit = native_function(robust / "misura.py", plan["robustEngine"], "robust_fit", np)

    def correction(terms, multiplier):
        result = np.empty_like(visits)
        for k in range(4):
            test = sectors == k
            matrix = np.kron(operator, terms[~test])
            coefficients, _ = robust_fit(matrix, contrasts[:, ~test].reshape(-1), multiplier)
            result[:, test] = (constraints @ coefficients.reshape(3, terms.shape[1])) @ terms[test].T
        np.testing.assert_allclose(result.sum(axis=0), 0, atol=1e-10, rtol=0)
        return result

    zero = np.zeros_like(visits)
    constant = correction(design[:, :1], None)
    affine = correction(design, None)
    huber = correction(design, 1)
    expected = prior_joint["p90HeldDn"]["joint"]
    actual = [pred["loss"](r) for r in contrasts - incidence @ affine]
    np.testing.assert_allclose(expected, actual, atol=1e-10, rtol=0)

    ranks = []
    for kind, key in (("haContinuumResidual", "residual_score"), ("broadR", "red")):
        values = {int(i): float(np.nanmedian((scope["env"] if primary[i] else scope["alternate"])[key][scope["selected"][i]]))
                  for i in np.flatnonzero(union)}
        if not np.isfinite(list(values.values())).all():
            raise ValueError("Nonfinite qualified reference ranking")
        chosen = choose(np, values, sectors, primary, centres)
        enough = len(chosen) >= 12 and len({row["sector"] for row in chosen}) == 4
        if not chosen:
            ranks.append(dict(rank=kind, pairs=0, supportQualified=False, outcomes=[]))
            continue
        tests = []
        for record in chosen:
            hi, lo = record["bright"], record["faint"]
            row = dict(record, brightXY=centres[hi].tolist(), faintXY=centres[lo].tolist())
            before = visits[:, hi] - visits[:, lo]
            for label, offsets in (("raw", zero), ("constant", constant), ("affine", affine), ("huber1", huber)):
                sample = before - (offsets[:, hi] - offsets[:, lo])
                np.testing.assert_allclose(np.mean(sample), np.mean(before), atol=1e-9, rtol=0)
                if label == "constant":
                    np.testing.assert_allclose(sample, before, atol=1e-9, rtol=0)
                centre = np.median(sample)
                row[label] = dict(contrastDn=sample.tolist(), temporalMadDn=float(np.median(abs(sample - centre))),
                                  temporalSpanDn=float(np.ptp(sample)), positiveVisits=int(np.count_nonzero(sample > 0)))
            tests.append(row)
        arms = {}
        for label in ("raw", "constant", "affine", "huber1"):
            arms[label] = dict(medianTemporalMadDn=float(np.median([r[label]["temporalMadDn"] for r in tests])),
                               medianTemporalSpanDn=float(np.median([r[label]["temporalSpanDn"] for r in tests])),
                               visitsWithPositiveContrast=sum(r[label]["positiveVisits"] for r in tests),
                               pairsWithAllVisitsPositive=sum(r[label]["positiveVisits"] == 4 for r in tests),
                               temporalMadImproved=sum(r[label]["temporalMadDn"] < r["raw"]["temporalMadDn"] - 1e-10 for r in tests),
                               temporalMadWorsened=sum(r[label]["temporalMadDn"] > r["raw"]["temporalMadDn"] + 1e-10 for r in tests))
        ranks.append(dict(rank=kind, pairs=len(tests), supportQualified=enough,
                          outcomes=tests, arms=arms, medianSeparationPx=float(np.median([r["separationPx"] for r in tests]))))

    report = dict(schema=plan["schema"], protocolSha256=authority, visits=pred["nights"], referenceCells=int(union.sum()),
                  fixedReferenceRanks=True, correctedJointP90Reproduced=True, realContrastRanks=ranks,
                  absoluteFluxValidated=False, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
