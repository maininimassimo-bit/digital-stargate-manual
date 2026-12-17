"""Transfer the M20 differential zero rule to isolated stars on four Orion visits."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def main(folder, orion, m20, output):
    root = Path(__file__).parent
    authority = "2e941e25812740eded4412f5c0dcbaa460efa178350502b65c93877bee2dff44"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    driver = orion / "misura.py"
    source = pinned(driver, plan["orionSource"]).decode()
    expected = json.loads(pinned(orion / "riscontro.json", plan["orionReceipt"]))
    predecessor = json.loads(pinned(m20 / "riscontro.json", plan["m20ZeroReceipt"]))
    if not predecessor["priorReplayExact"] or predecessor["targets"] != 287:
        raise ValueError("M20 zero transfer baseline differs")
    token = '        native = q["shifted_weights"](empirical, dx, dy)'
    if source.count(token) != 1:
        raise ValueError("Frozen instrumentation boundary differs")
    source = source.replace(token, token + "\n        measure_widths(q, ref, star, visit, empirical, dx, dy, data, nuisance)")

    observations, kernels, stars = {}, {}, {}
    residual_counts = Counter()
    np = None

    def measure_widths(q, ref, star, visit, empirical, dx, dy, data, nuisance):
        nonlocal np
        np = q["np"]
        ident = star["id"]
        stars[ident] = star
        if ref not in kernels:
            grid = np.arange(23) - 11
            copies = {}
            for factor in plan["widths"]:
                if factor == 1:
                    copies[factor] = empirical
                    continue
                moved = grid / factor
                horizontal = np.stack([np.interp(moved, grid, row, left=0, right=0) for row in empirical])
                resized = np.stack([np.interp(moved, grid, row, left=0, right=0) for row in horizontal.T]).T
                copies[factor] = resized / resized.sum()
            kernels[ref] = copies
        trial = {}
        for factor, kernel in kernels[ref].items():
            try:
                profile = q["shifted_weights"](kernel, dx, dy)
            except ValueError as exc:
                if str(exc) != "Shifted PSF loses too much modeled flux":
                    raise
                residual_counts["supportMass"] += 1
                continue
            flux, _ = q["fit_projected"](data.ravel(), profile.ravel(), nuisance)
            if flux <= 0:
                residual_counts["nonpositiveFlux"] += 1
                continue
            trial[factor] = visit["zpMag"] - 2.5 * float(np.log10(flux))
        observations[ref, ident] = trial

    module = dict(__file__=str(driver), __name__="orion_replay", measure_widths=measure_widths)
    exec(compile(source, str(driver), "exec"), module)
    previous_args = sys.argv[:]
    try:
        archived = module["main"](folder)
    finally:
        sys.argv = previous_args
    if archived != expected:
        raise ValueError("Orion nominal receipt did not reproduce")
    pair_refs = [row["visits"] for row in archived["pairs"]]
    visits = sorted({ref for block in pair_refs for ref in block})
    common_baseline = set.intersection(*({row["id"] for row in pair["measurements"]} for pair in archived["pairs"]))
    eligible = {ident for ident in common_baseline
                if all(set(observations.get((ref, ident), {})) == set(plan["widths"]) for ref in visits)}
    for pair in archived["pairs"]:
        for ref, side in zip(pair["visits"], ("first", "second"), strict=True):
            for row in pair["measurements"]:
                if observations[ref, row["id"]][1] != row[side]["empirical"]:
                    raise ValueError("Nominal photometry did not reproduce")

    def snapshot(ids, factor, ref, calib):
        return np.array([observations[ref, ident][factor] + calib - stars[ident]["r"] for ident in ids])

    def abs_metrics(values):
        return dict(median=float(np.median(np.abs(values))), p90=float(np.quantile(np.abs(values), .9)))

    folds = []
    for axis, pos in (("ra", 0), ("dec", 1)):
        order = sorted(eligible, key=lambda identifier: (stars[identifier]["sky"][pos], identifier))
        n = len(order) // 2
        halves = [order[:n], order[n:]]
        if min(map(len, halves)) < plan["minimumPerHalf"]:
            raise ValueError("Insufficient independent holdout support")
        for index, (train, test) in enumerate((halves, halves[::-1])):
            if set(train) & set(test):
                raise ValueError("Photometric holdout overlaps")
            offset = {ref: float(-np.median(snapshot(train, 1, ref, 0))) for ref in visits}
            models = []
            for factor in plan["widths"]:
                delta = {ref: float(np.median([observations[ref, ident][1] - observations[ref, ident][factor]
                                                for ident in train])) for ref in visits}
                common = {ref: snapshot(test, factor, ref, offset[ref]) for ref in visits}
                calibrated = {ref: snapshot(test, factor, ref, offset[ref] + delta[ref]) for ref in visits}
                models.append(dict(width=factor, deltaMag=delta,
                                   visits=[dict(visit=ref, common=abs_metrics(common[ref]),
                                                calibrated=abs_metrics(calibrated[ref])) for ref in visits],
                                   repeats=[dict(visits=[a, b], common=abs_metrics(common[b]-common[a]),
                                                 calibrated=abs_metrics(calibrated[b]-calibrated[a])) for a, b in pair_refs]))
            folds.append(dict(axis=axis, trainingSide=index, trainingIds=train, heldIds=test, models=models))
    report = dict(schema=plan["schema"], protocolSha256=authority, exactOrionNominalReplay=True, visits=visits,
                  baselineCommonStars=len(common_baseline), commonWidthsStars=len(eligible),
                  excludedFromCommon=sorted(common_baseline - eligible), candidateFailures=dict(residual_counts),
                  crowdedFieldTransferQualified=False, nativeExecutions=0, scientificClosures=0, folds=folds)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
