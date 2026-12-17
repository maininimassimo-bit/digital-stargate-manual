"""Stress one archived blend estimator with fixed width and position errors."""
from collections import defaultdict
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from itertools import product
import json
from pathlib import Path
import sys

PLAN_SHA = "0b2f54bf27fb9191cf4d51dc4908b6093ec0ed2b62665342b78740c0c0de5584"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return raw


def main(args, output):
    root = Path(__file__).parent
    plan = json.loads(checked(root / "protocollo.json", PLAN_SHA).decode("utf-8-sig"))
    baseline = root.parent / "BKL046-ZTF-M20-Blend-Controllo-Compagna-2019-20261207"
    source = checked(baseline / "controllo-compagna.py", plan["historicalDriverSha256"]).decode()
    expected = json.loads(checked(baseline / "riscontro.json", plan["historicalReportSha256"]))
    model_keys = [(role, width, offset) for role, width, offset in
                  product(plan["widthRoles"], plan["widthFactors"], plan["companionPositionShiftsPixels"])
                  if not (role == "companionOnly" and width == 1)]
    samples = defaultdict(lambda: [[], [], [], 0])
    scope = {}

    def prepare_width(targets, companions, directions, empirical, sigma, fitted):
        np = scope["np"]
        radius = scope["extent"]
        offsets = np.arange(empirical.shape[0]) - (empirical.shape[0] - 1) / 2
        assert empirical.shape == (23, 23)
        kernels = {}
        for width in plan["widthFactors"]:
            if width == 1:
                kernels[width] = empirical
                continue
            cut = offsets / width
            tmp = np.stack([np.interp(cut, offsets, row, left=0, right=0) for row in empirical])
            scaled = np.stack([np.interp(cut, offsets, row, left=0, right=0) for row in tmp.T]).T
            assert np.isfinite(scaled).all() and scaled.sum() > 0
            kernels[width] = scaled / scaled.sum()
        bank = []
        for target, companion, direction, setup in zip(targets, companions, directions, fitted, strict=True):
            _, valid, _, _, original = setup
            p, q = np.rint([target, companion]).astype(int)
            origin = np.minimum(p, q) - radius
            yy, xx = np.indices(valid.shape)
            models = {}
            for role, factor, offset in model_keys:
                if factor == 1:
                    models[role, factor, offset] = original["exact" if offset == 0 else "companion050"]
                    continue
                layers = []
                for pos, kfactor in ((target, factor if role == "both" else 1), (companion + offset * direction, factor)):
                    center = np.rint(pos).astype(int)
                    try:
                        stamp = scope["shifted_weights"](kernels[kfactor], *(pos - center))
                    except ValueError as exc:
                        if str(exc) != "Shifted PSF loses too much modeled flux":
                            raise
                        break
                    cx, cy = center - origin
                    iy, ix = np.nonzero((abs(yy - cy) <= radius) & (abs(xx - cx) <= radius))
                    plane = np.zeros(valid.shape)
                    plane[iy, ix] = stamp[iy - cy + radius, ix - cx + radius]
                    layers.append(plane)
                if len(layers) != 2:
                    models[role, factor, offset] = None
                    continue
                design = np.stack([v[valid] for v in (*layers, np.ones(valid.shape),
                                  xx - xx.mean(), yy - yy.mean())], axis=1)
                if np.linalg.matrix_rank(design) != 5:
                    raise ValueError("WIDTH_DESIGN_RANK")
                weights = np.linalg.pinv(design)[:2]
                models[role, factor, offset] = (weights, sigma * np.sqrt(np.sum(weights ** 2, axis=1)))
            bank.append(models)
        return bank

    def capture(visit, side, sep, mag, repeat, models, companion, double, valid, flux):
        for (role, factor, offset), fit in models.items():
            key = (visit, side, sep, mag, repeat, role, factor, offset)
            bucket = samples[key]
            if fit is None:
                bucket[3] += 1
                continue
            weights, noise = fit
            ghost, combined = weights @ companion[valid], weights @ double[valid]
            ref_weights, ref_noise = models["both", 1, offset]
            bucket[2].append(bool((ref_weights @ companion[valid])[0] >= 5 * ref_noise[0]))
            bucket[0].append(bool(ghost[0] >= 5 * noise[0]))
            bucket[1].append((float(combined[0] / flux - 1),
                              bool((combined >= 5 * noise).all())))

    def bind(text, needle, replacement):
        if text.count(needle) != 1:
            raise ValueError("REPLAY_HOOK_BOUNDARY")
        return text.replace(needle, replacement)

    source = bind(source, "            noise={label:np.stack([m[4][label][1] for m in fits_at_site]) for label in PERTURBATIONS}",
        """            widths=prepare_width(centers,projected[sep][selected],displacements,empirical,visit["sigmaPixDn"],fits_at_site)
            noise={label:np.stack([m[4][label][1] for m in fits_at_site]) for label in PERTURBATIONS}""")
    source = bind(source, "                    for buffer,valid,support,kernels,fit in fits_at_site:",
                  "                    for k,(buffer,valid,support,kernels,fit) in enumerate(fits_at_site):")
    source = bind(source, "                        double[support[1]]+=comp_draw",
        """                        double[support[1]]+=comp_draw
                        capture(visit["ref"],side,sep,mag,repeat,widths[k],comp_only,double,valid,flux)""")
    scope.update(__name__="width_replay", prepare_width=prepare_width, capture=capture)
    original_argv = sys.argv
    buffer = StringIO()
    try:
        sys.argv = [str(baseline / "controllo-compagna.py"), *args]
        with redirect_stdout(buffer):
            exec(compile(source, str(baseline / "controllo-compagna.py"), "exec"), scope)
    finally:
        sys.argv = original_argv
    if json.loads(buffer.getvalue()) != expected:
        raise ValueError("HISTORICAL_COMPANION_REPLAY_MISMATCH")

    np = scope["np"]
    rows = []
    for key, (ghost, combined, matched, missing) in sorted(samples.items()):
        visit, side, sep, mag, repeat, role, factor, offset = key
        rows.append(dict(visit=visit, side=side, separationArcsec=sep, magnitude=mag, repeat=repeat,
                         fittedWidthRole=role, fittedWidthFactor=factor, fittedCompanionOffsetPixels=offset,
                         scenes=len(ghost)+missing, eligibleScenes=len(ghost), unsupportedWidthScenes=missing,
                         falseFaintTarget=sum(ghost), matchedWidthFalseFaintTarget=sum(matched),
                         bothAboveThreshold=sum(v for _, v in combined),
                         medianSignedTargetBias=float(np.median([value for value, _ in combined])) if combined else None))
    original_checks = 0
    for row in rows:
        if row["fittedWidthFactor"] != 1:
            continue
        side = row["side"]
        pair = next(pair for pair in expected["pairs"] if pair[side] == row["visit"])
        matched_case = next(case for case in pair["cases"][side] if case["separationArcsec"] == row["separationArcsec"]
                            and case["magnitudeIfTargetPresent"] == row["magnitude"])
        label = "exact" if row["fittedCompanionOffsetPixels"] == 0 else "companion050"
        want = matched_case["companionOnly"][label][row["repeat"]]["apparentTarget5Sigma"]
        assert want == row["falseFaintTarget"]
        original_checks += 1
    assert len(rows) == 1800 and original_checks == 360
    report = dict(schema="BKL046_ZTF_M20_BLEND_PSF_WIDTH_V1", protocolSha256=PLAN_SHA,
                  historicalReplayExact=True, matchedBaselineAggregates=original_checks,
                  physicalPsfWidthQualified=False, nativeExecutions=0, scientificClosures=0, rows=rows)
    with output.open("x", encoding="utf-8", newline="\n") as result:
        json.dump(report, result, sort_keys=True, indent=2, allow_nan=False)
        result.write("\n")


if __name__ == "__main__":
    main(sys.argv[1:-1], Path(sys.argv[-1]))