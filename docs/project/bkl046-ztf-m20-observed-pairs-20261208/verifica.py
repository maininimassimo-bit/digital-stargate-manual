"""Measure repeatability of observed PS1-prior pairs in archived ZTF visits."""
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys

PLAN_SHA = "1c79fdd0c61c3b69ecf8dd8f5e115b27aad95745b06bef7cbaa63de85967d11b"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return raw


def numeric(row, key, fallback):
    try:
        return float(row[key])
    except ValueError:
        return fallback


def catalog_pairs(np, path, plan):
    sys.path.insert(0, "O:/BKL046-N6-PSF-scipy-1.16.3/site")
    from scipy.spatial import cKDTree

    rows = list(csv.DictReader(StringIO(checked(path, plan["catalogSha256"]).decode("utf-8-sig"))))
    assert len({row["objID"] for row in rows}) == len(rows)
    positions = np.array([(float(row["raMean"]), float(row["decMean"])) for row in rows])
    center = np.array(plan["centerDegrees"])
    xy = (positions - center) * [3600 * np.cos(np.deg2rad(center[1])), 3600]
    tree = cKDTree(xy)
    magnitudes = np.array([numeric(row, "rMeanPSFMag", np.inf) for row in rows])
    lower, upper = plan["rMagnitudeLimits"]
    qualified = {i for i, row in enumerate(rows) if lower <= magnitudes[i] <= upper
                 and np.linalg.norm(xy[i]) <= plan["selectionRadiusArcsec"]
                 and 0 <= numeric(row, "rMeanPSFMagErr", np.inf) <= plan["rMagnitudeErrorMaximum"]
                 and numeric(row, "nr", 0) >= plan["minimumRDetections"]
                 and abs(magnitudes[i] - numeric(row, "rMeanKronMag", np.inf)) <= plan["maxAbsolutePsfKronDifference"]}
    minimum, maximum = plan["pairSeparationArcsec"]
    low_contrast, high_contrast = plan["pairContrastRmag"]
    catalog = []
    for a, b in sorted(tree.query_pairs(maximum)):
        separation = float(np.linalg.norm(xy[a] - xy[b]))
        if a not in qualified or b not in qualified or not minimum <= separation <= maximum:
            continue
        faint, bright = sorted((a, b), key=lambda k: -magnitudes[k])
        if not low_contrast <= magnitudes[faint] - magnitudes[bright] <= high_contrast:
            continue
        others = (set(tree.query_ball_point(xy[a], plan["neighborSearchArcsec"])) |
                  set(tree.query_ball_point(xy[b], plan["neighborSearchArcsec"]))) - {a, b}
        if any(not np.isfinite(magnitudes[k]) or
               magnitudes[k] <= magnitudes[faint] + plan["neighborContrastLimitFromFaintComponentMag"] for k in others):
            continue
        catalog.append(dict(faint=rows[faint]["objID"], bright=rows[bright]["objID"],
                            positions=positions[[faint, bright]].tolist(), separation=separation,
                            magnitudes=magnitudes[[faint, bright]].tolist(), strictIsolated=not bool(others)))
    ids = [row[label] for row in catalog for label in ("faint", "bright")]
    assert len(set(ids)) == len(ids)
    return catalog


def measure(q, row, image, mask, iw, mw, h, visit, empirical):
    np = q["np"]
    radius, axis = q["extent"], q["axis"]
    positions = np.array(row["positions"])
    x, y = iw.world_to_pixel_values(*positions.T)
    mx, my = mw.world_to_pixel_values(*positions.T)
    all_pos = np.array([x, y, mx, my])
    if not np.isfinite(all_pos).all():
        return dict(status="NONFINITE_WCS")
    center = np.rint(all_pos).astype(int)
    if np.max(abs((all_pos[:2] - center[:2]) - (all_pos[2:] - center[2:]))) > 0.02:
        return dict(status="MASK_GRID_MISMATCH")
    if min(center[0]) - radius < 0 or max(center[0]) + radius >= image.shape[1] or \
       min(center[1]) - radius < 0 or max(center[1]) + radius >= image.shape[0] or \
       min(center[2]) - radius < 0 or max(center[2]) + radius >= mask.shape[1] or \
       min(center[3]) - radius < 0 or max(center[3]) + radius >= mask.shape[0]:
        return dict(status="OUTSIDE")
    centers = center[:2].T
    lo = centers.min(axis=0) - radius
    hi = centers.max(axis=0) + radius + 1
    support = np.zeros(tuple((hi - lo)[::-1]), dtype=bool)
    px, py = np.indices(support.shape)[::-1]
    layers = []
    for i, (cx, cy) in enumerate(centers):
        patch = np.ix_(cy - lo[1] + axis, cx - lo[0] + axis)
        mask_values = mask[np.ix_(center[3, i] + axis, center[2, i] + axis)].astype(np.uint32)
        if np.any(mask_values & (0xFFFFFFFF ^ 2050)):
            return dict(status="MASKED_PIXEL")
        try:
            weights = q["shifted_weights"](empirical, x[i] - cx, y[i] - cy)
        except ValueError as exc:
            if str(exc) != "Shifted PSF loses too much modeled flux":
                raise
            return dict(status="PSF_MASS")
        template = np.zeros(support.shape)
        template[patch] = weights
        support[patch] = True
        layers.append(template)
    pixels = image[lo[1]:hi[1], lo[0]:hi[0]][support]
    if not np.isfinite(pixels).all() or pixels.max() >= .8 * h["SATURATE"]:
        return dict(status="NONFINITE_OR_SATURATION")
    cols = np.stack([a[support] for a in (*layers, np.ones(support.shape), px - px.mean(), py - py.mean())], axis=1)
    if np.linalg.matrix_rank(cols) != 5:
        return dict(status="DESIGN_RANK")
    one = np.linalg.pinv(cols[:, [0, 2, 3, 4]])
    two = np.linalg.pinv(cols)
    fitted = [float((one @ pixels)[0]), *[float(value) for value in (two @ pixels)[:2]]]
    residuals = [float(np.sqrt(np.mean((pixels - design @ (weights @ pixels)) ** 2)))
                 for design, weights in ((cols[:, [0, 2, 3, 4]], one), (cols, two))]
    formal = [float(visit["sigmaPixDn"] * np.linalg.norm(row)) for row in (one[0], two[0], two[1])]
    mags = [float(visit["zpMag"] - 2.5 * np.log10(value)) if value > 0 else None for value in fitted]
    return dict(status="OK", faintSingleMag=mags[0], faintJointMag=mags[1], brightJointMag=mags[2],
                fluxDn=fitted, formalSigmaDn=formal, stampRmsDn=residuals, pixels=int(support.sum()))


def main(args, output):
    root = Path(__file__).parent
    plan = json.loads(checked(root / "protocollo.json", PLAN_SHA).decode("utf-8-sig"))
    baseline = Path(args[2])
    driver = baseline / "misura.py"
    source = checked(driver, plan["wideDriverSha256"]).decode()
    expected = json.loads(checked(baseline / "riscontro.json", plan["wideReportSha256"]))
    results = {}

    def observe(q, visits, reference):
        np = q["np"]
        candidates = catalog_pairs(np, Path(args[0]) / "ps1.csv", plan)
        fitted = []
        for ref, visit in sorted(visits.items()):
            empirical = q["psf_stamp"](visit)
            image, h, iw = q["image_for"](ref, "sciimg")
            mask, _, mw = q["image_for"](ref, "mskimg")
            assert h["SATURATE"] > 0
            fitted.append((ref, [measure(q, row, image, mask, iw, mw, h, visit, empirical) for row in candidates]))
        by_visit = dict(fitted)
        repeats = []
        for pair in reference["pairs"]:
            a, b = pair["bright"], pair["dark"]
            for i, star in enumerate(candidates):
                left, right = by_visit[a][i], by_visit[b][i]
                row = dict(faint=star["faint"], bright=star["bright"], separation=star["separation"],
                           isolated=star["strictIsolated"], visits=[a, b])
                if left["status"] == right["status"] == "OK" and all(
                    rec[key] is not None for rec in (left, right) for key in ("faintSingleMag", "faintJointMag")
                ):
                    row.update(status="COMPARABLE", singleDelta=right["faintSingleMag"] - left["faintSingleMag"],
                               jointDelta=right["faintJointMag"] - left["faintJointMag"])
                else:
                    row.update(status="MISSING_COMPARISON", imageFitStatuses=[left["status"], right["status"]])
                repeats.append(row)
        results.update(candidates=candidates, fits=by_visit, repeatability=repeats,
                       statusCounts=dict(Counter(row["status"] for row in repeats)))

    hook = '    q.update(visit=visits.__getitem__, image_for=wide_reader(q, inputs))'
    assert source.count(hook) == 1
    scope = dict(__name__="observed_pair_replay", observe=observe)
    exec(compile(source.replace(hook, hook + '\n    observe(q,visits,reference)'), str(driver), "exec"), scope)
    argv = sys.argv
    try:
        replay = scope["main"](*(Path(arg) for arg in args))
    finally:
        sys.argv = argv
    assert replay == expected
    report = dict(schema="BKL046_ZTF_M20_OBSERVED_PAIR_RESULT_V1", protocolSha256=PLAN_SHA,
                  historicalReplayExact=True, nativeExecutions=0, scientificClosures=0,
                  absoluteComponentFluxQualified=False, **results)
    with output.open("x", encoding="utf-8", newline="\n") as result:
        json.dump(report, result, sort_keys=True, indent=2, allow_nan=False)
        result.write("\n")


if __name__ == "__main__":
    main(sys.argv[1:-1], Path(sys.argv[-1]))