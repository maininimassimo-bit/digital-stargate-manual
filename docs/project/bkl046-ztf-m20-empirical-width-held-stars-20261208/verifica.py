"""Measure empirical center PSF width in spatially held isolated M20 stars."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

PLAN_SHA = "fc41d4815ced5c401bc90437293395d84320222dd1e1220bfbb9022192476cf0"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return raw


def patch(source, needle, replacement):
    if source.count(needle) != 1:
        raise ValueError("REPLAY_BOUNDARY")
    return source.replace(needle, replacement)


def main(args, output):
    root = Path(__file__).parent
    plan = json.loads(checked(root / "protocollo.json", PLAN_SHA).decode("utf-8-sig"))
    baseline = root.parent / "BKL046-ZTF-M20-Larghezza-PSF-Riservata-20261207"
    source = checked(baseline / "larghezza-m20.py", plan["historicalDriverSha256"]).decode()
    expected = json.loads(checked(baseline / "riscontro.json", plan["historicalReportSha256"]))
    observed = {}
    kernels = {}
    retained = {}

    def record_model(q, ref, star, empirical, dx, dy, model):
        np = q["np"]
        if ref not in kernels:
            axis = np.arange(23) - 11
            assert empirical.shape == (23, 23)
            local = {}
            for factor in plan["widthFactors"]:
                if factor == 1:
                    local[factor] = empirical
                    continue
                moved = axis / factor
                horizontal = np.stack([np.interp(moved, axis, row, left=0, right=0) for row in empirical])
                resized = np.stack([np.interp(moved, axis, row, left=0, right=0) for row in horizontal.T]).T
                assert resized.sum() > 0 and np.isfinite(resized).all()
                local[factor] = resized / resized.sum()
            kernels[ref] = local
        results = {}
        for factor, value in kernels[ref].items():
            try:
                shifted = q["shifted_weights"](value, dx, dy)
            except ValueError as exc:
                if str(exc) != "Shifted PSF loses too much modeled flux":
                    raise
                results[factor] = dict(status="SUPPORT_MASS")
                continue
            result = model(shifted)
            results[factor] = dict(result, status="OK" if result["mag"] is not None else "NONPOSITIVE_FLUX")
        observed[ref, star["id"]] = results

    def load_helper(path, helper_sha):
        code = checked(path, helper_sha).decode()
        needle = '        output[star["id"]] = dict(status="ok", magnitudes={'
        code = patch(code, needle, "        record_model(q, ref, star, empirical, dx, dy, model)\n" + needle)
        scope = {"__name__": "empirical_width_helper", "record_model": record_model}
        exec(compile(code, str(path), "exec"), scope)
        return scope

    def capture_cohort(np, stars, reports, eligible, baseline_report):
        retained.update(np=np, stars=stars, reports=reports, eligible=eligible, pairs=baseline_report["pairs"])

    source = patch(source, "    ops = runpy.run_path(str(helper))", "    ops = load_helper(helper,WIDTH_CODE)")
    needle = '    if len(eligible) != 30:'
    source = patch(source, needle, '    capture_cohort(np,stars,reports,eligible,old)\n' + needle)
    scope = dict(__name__="empirical_width_replay", load_helper=load_helper, capture_cohort=capture_cohort)
    exec(compile(source, str(baseline / "larghezza-m20.py"), "exec"), scope)
    argv = sys.argv
    try:
        replay = scope["main"](*(Path(arg) for arg in args))
    finally:
        sys.argv = argv
    assert replay == expected
    np, stars, reports, eligible, pairs = (retained[k] for k in ("np", "stars", "reports", "eligible", "pairs"))
    refs = sorted(reports)
    assert len(refs) == 10 and len(eligible) == 30
    counts = Counter()
    usable = []
    for star in sorted(eligible):
        checks = [observed[ref, star][factor]["status"] for ref in refs for factor in plan["widthFactors"]]
        counts.update(checks)
        for ref in refs:
            exact = observed[ref, star][1]
            assert exact["status"] == "OK"
            assert abs(exact["mag"] - reports[ref][star]["empirical"]["mag"]) < 1e-10
        if all(value == "OK" for value in checks):
            usable.append(star)

    folds = []
    for axis, coordinate in (("ra", 0), ("dec", 1)):
        ranked = sorted(eligible, key=lambda identifier: (stars[identifier][coordinate], identifier))
        lower, upper = [star for star in ranked[:15] if star in usable], [star for star in ranked[15:] if star in usable]
        for direction, train, held in (("low", lower, upper), ("high", upper, lower)):
            metadata = dict(axis=axis, trainingSide=direction, training=len(train), held=len(held))
            if min(len(train), len(held)) < 5:
                folds.append(dict(metadata, status="INSUFFICIENT_WIDTH_SUPPORT"))
                continue
            choices, visits = {}, {}
            for ref in refs:
                loss = {f: float(np.median([observed[ref, star][f]["relativeLoss"] for star in train]))
                        for f in plan["widthFactors"]}
                selected = min(loss, key=lambda f: (loss[f], abs(f - 1), f))
                choices[ref] = selected
                cases = {}
                for model, chosen in (("original", 1), ("trained", selected)):
                    cases[model] = float(np.median([observed[ref, star][chosen]["relativeLoss"] for star in held]))
                visits[ref] = cases
            photometry = []
            for pair in pairs:
                a, b = pair["visits"]
                compared = {}
                for name, f, g in (("original", 1, 1), ("trained", choices[a], choices[b])):
                    delta = np.array([observed[b, star][g]["mag"] - observed[a, star][f]["mag"] for star in held])
                    compared[name] = dict(medianAbsoluteDifference=float(np.median(abs(delta))),
                                          p90AfterOffset=float(np.percentile(abs(delta - np.median(delta)), 90)))
                photometry.append(dict(visits=[a, b], models=compared))
            folds.append(dict(metadata, status="EVALUATED", choices=choices, stampLoss=visits, photometry=photometry))
    report = dict(schema="BKL046_ZTF_M20_EMPIRICAL_WIDTH_HELD_STAR_V1", protocolSha256=PLAN_SHA,
                  historicalReplayExact=True, originalCommonStars=30, allModelCommonStars=len(usable),
                  visitCount=len(refs), candidateSupports=dict(counts), folds=folds,
                  nativeExecutions=0, scientificClosures=0, crowdedFieldCalibrationQualified=False)
    with output.open("x", encoding="utf-8", newline="\n") as result:
        json.dump(report, result, sort_keys=True, indent=2, allow_nan=False)
        result.write("\n")


if __name__ == "__main__":
    main(sys.argv[1:-1], Path(sys.argv[-1]))