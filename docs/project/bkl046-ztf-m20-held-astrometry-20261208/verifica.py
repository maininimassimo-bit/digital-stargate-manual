"""Measure model-relative, spatially held astrometry on the frozen M20 stars."""
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

PLAN_SHA = "1365b88a2bb426dc8f575dcc5be24a5e8b3983c5e29dab3f75dd26489b18cf7c"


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
    baseline = root.parent / "BKL046-ZTF-M20-PSF-Empirica-Riservata-20261208"
    driver = baseline / "verifica.py"
    source = checked(driver, plan["historicalDriverSha256"]).decode()
    positions, retained = {}, {}
    grid = sorted(product(plan["gridShiftPixels"], repeat=2), key=lambda xy: (sum(v * v for v in xy), xy))
    edge = max(abs(value) for value in plan["gridShiftPixels"])

    def sample_center(q, ref, star, profiles, dx, dy, model):
        fitted = {}
        for factor in plan["widthFactors"]:
            best = None
            for x, y in grid:
                try:
                    weights = q["shifted_weights"](profiles[factor], dx + x, dy + y)
                except ValueError as exc:
                    if str(exc) != "Shifted PSF loses too much modeled flux":
                        raise
                    continue
                score = model(weights)
                if score["mag"] is None:
                    continue
                if best is None or score["relativeLoss"] < best["loss"]:
                    best = dict(dx=x, dy=y, loss=score["relativeLoss"],
                                boundary=abs(x) == edge or abs(y) == edge)
            fitted[factor] = best
        positions[ref, star["id"]] = fitted

    def capture_roster(np, stars, eligible, pair_info):
        retained.update(np=np, stars=stars, eligible=eligible, pairs=pair_info)

    anchor = '        observed[ref, star["id"]] = results'
    source = patch(source, anchor, '        sample_center(q,ref,star,kernels[ref],dx,dy,model)\n' + anchor)
    anchor = '        retained.update(np=np, stars=stars, reports=reports, eligible=eligible, pairs=baseline_report["pairs"])'
    source = patch(source, anchor, anchor + '\n        capture_roster(np,stars,eligible,baseline_report["pairs"])')
    scope = dict(__file__=str(driver), __name__="centroid_replay", sample_center=sample_center,
                 capture_roster=capture_roster)
    exec(compile(source, str(driver), "exec"), scope)
    with TemporaryDirectory(prefix="M20-held-centers-") as directory:
        replay = Path(directory) / "baseline.json"
        scope["main"](args, replay)
        checked(replay, plan["historicalReportSha256"])

    np, stars, original, pairs = (retained[key] for key in ("np", "stars", "eligible", "pairs"))
    refs = sorted({ref for pair in pairs for ref in pair["visits"]})
    require_count = 30
    assert len(refs) == 10 and len(original) == require_count
    counts, estimates = Counter(), {}
    for ref, star in product(refs, sorted(original)):
        fitted = positions[ref, star]
        nominal = fitted[1.0]
        if nominal is None or nominal["boundary"]:
            counts["nominalBoundaryOrMissing"] += 1
            continue
        if any(fit is None or fit["boundary"] for fit in fitted.values()):
            counts["nonNominalBoundaryOrMissing"] += 1
            continue
        estimates[ref, star] = fitted
        counts["matchedCentroidFits"] += 1
    distances = lambda coordinates: np.linalg.norm(coordinates, axis=1)
    coords = lambda ref, roster, factor: np.array([(estimates[ref, star][factor]["dx"],
                                                   estimates[ref, star][factor]["dy"]) for star in roster])
    folds = []
    for axis, coordinate in (("ra", 0), ("dec", 1)):
        ranked = sorted(original, key=lambda identifier: (stars[identifier][coordinate], identifier))
        lower, upper = ranked[:15], ranked[15:]
        for direction, train, held in (("low", lower, upper), ("high", upper, lower)):
            rows = []
            for ref in refs:
                training = [star for star in train if (ref, star) in estimates]
                verification = [star for star in held if (ref, star) in estimates]
                if min(len(training), len(verification)) < 5:
                    rows.append(dict(visit=ref, status="INSUFFICIENT_MATCHED_STARS",
                                     training=len(training), held=len(verification)))
                    continue
                nominal_train, nominal_test = (coords(ref, roster, 1.0) for roster in (training, verification))
                correction = np.median(nominal_train, axis=0)
                raw = distances(nominal_test)
                corrected = distances(nominal_test - correction)
                width_change = np.maximum(distances(coords(ref, verification, 0.90) - nominal_test),
                                          distances(coords(ref, verification, 1.10) - nominal_test))
                rows.append(dict(visit=ref, status="EVALUATED", training=len(training), held=len(verification),
                                 fittedCorrectionPixels=correction.tolist(), medianRawPx=float(np.median(raw)),
                                 medianCorrectedPx=float(np.median(corrected)),
                                 atLeastHalfPixelRaw=int((raw >= .5).sum()),
                                 atLeastHalfPixelCorrected=int((corrected >= .5).sum()),
                                 widthSensitivityP90Px=float(np.percentile(width_change, 90))))
            folds.append(dict(axis=axis, trainingSide=direction, visits=rows))
    report = dict(schema="BKL046_ZTF_M20_HELD_ASTROMETRY_V1", protocolSha256=PLAN_SHA,
                  historicalReplayExact=True, originalCommonStars=len(original), visits=len(refs),
                  supportCounts=dict(counts), folds=folds, nativeExecutions=0, scientificClosures=0,
                  crowdedFieldAstrometryQualified=False)
    with output.open("x", encoding="utf-8", newline="\n") as result:
        json.dump(report, result, sort_keys=True, indent=2, allow_nan=False)
        result.write("\n")


if __name__ == "__main__":
    main(sys.argv[1:-1], Path(sys.argv[-1]))