"""Score leave-one-exposure-out recovery of artificially censored raw CFA codes."""
import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import runpy
import sys


def sha(path):
    with path.open("rb") as data:
        return file_digest(data, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser()
    for name in ("protocol", "alternativeKit", "coordinateKit", "lightArchive",
                 "lightReceipt", "darkArchive", "dependencies", "report"):
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    raw = a.protocol.read_bytes()
    p = json.loads(raw)
    assert sha(a.alternativeKit / "misura.py") == p["alternativeProgram"]
    alt = runpy.run_path(str(a.alternativeKit / "misura.py"))
    assert sha(a.alternativeKit / "riscontro.json") == p["alternativeReport"]
    alt_report = json.loads((a.alternativeKit / "riscontro.json").read_bytes())
    assert alt_report["programSha256"] == p["alternativeProgram"]
    assert sha(a.alternativeKit / "protocollo.json") == alt_report["protocolSha256"]
    controls = json.loads((a.alternativeKit / "protocollo.json").read_bytes())
    assert sha(a.coordinateKit / "misura.py") == controls["coordinateProgramSha256"]
    base = runpy.run_path(str(a.coordinateKit / "misura.py"))
    pinned = base["pinned_json"]
    origin = pinned(a.coordinateKit / "riscontro.json", controls["coordinateReportSha256"])
    frozen = pinned(a.coordinateKit / "protocollo.json", origin["protocolSha256"])
    geo = pinned(a.coordinateKit / "geometria-riscontro.json", frozen["geometry"])
    darks = pinned(a.coordinateKit / "calibratori-riscontro.json", frozen["darkReceipt"])["sourceMembers"]["dark"]
    lights = pinned(a.lightReceipt, frozen["lightReceipt"])["rows"]
    assert len(lights) == len(darks) == 15
    assert sha(a.lightArchive) == frozen["lightArchive"] and sha(a.darkArchive) == frozen["darkArchive"]

    sys.path.insert(0, str(a.dependencies))
    import numpy as np
    import astropy
    from astropy.io import fits
    assert (np.__version__, astropy.__version__) == ("2.3.5", "7.2.0")
    read_frames, project, nearest = (alt[key] for key in ("read_frames", "transform", "nearest"))
    models = base["MODELS"]
    transforms = {row["member"]: row for row in geo["referenceToInputAffine"]}
    dark = next(read_frames(np, fits, a.darkArchive, darks[:1], "file", "date", "Dark"))
    defect, = np.argwhere(dark == 65535)[:, ::-1]
    del dark
    maximum = np.array(geo["imageShapeXY"]) - 1
    margin = frozen["margin"]
    low = p["censorCode"]
    high = p["targetRanges"][-1][-1]
    assert p["targetRanges"] == [[low, 50000], [50000, high]]

    forward, frames = [], []
    truth = []
    for index, image in enumerate(read_frames(np, fits, a.lightArchive, lights, "member", "dateObs", "Light")):
        xy = np.argwhere((image >= low) & (image < high))[:, ::-1]
        matrices = {m: np.eye(3) for m in models}
        if index:
            for m in models[1:]:
                matrices[m] = np.array(transforms[lights[index]["member"]][m])
        forward.append(matrices)
        positions = {m: project(xy, np.linalg.inv(matrices[m])) for m in models}
        inside = np.logical_and.reduce([
            ((v >= margin) & (v <= maximum - margin)).all(axis=1) for v in positions.values()
        ]) & (xy != defect).any(axis=1)
        xy = xy[inside]
        truth.append(image[xy[:, 1], xy[:, 0]].copy())
        frames.append((xy, {k: v[inside] for k, v in positions.items()}))

    designs = [("affineConsensus", 1), ("bilinearConsensus", 1)]
    samples = [{design: np.full((len(xy), len(lights)), np.nan, np.float32) for design in designs}
               for xy, _ in frames]
    for j, image in enumerate(read_frames(np, fits, a.lightArchive, lights, "member", "dateObs", "Light")):
        for i, (xy, positions) in enumerate(frames):
            if i == j:
                continue
            grids, distances = {}, {}
            for m in models:
                grids[m], distances[m] = nearest(np, project(positions[m], forward[j][m]), xy % 2)
                assert ((grids[m] >= 0) & (grids[m] <= maximum)).all()
            same = (grids["binned"] == grids["mosaic"]).all(axis=1)
            for design, radius in designs:
                if design == "bilinearConsensus":
                    coords = {m: (project(positions[m], forward[j][m]) - xy % 2) / 2 for m in ("binned", "mosaic")}
                    lower = {m: np.floor(q).astype(int) for m, q in coords.items()}
                    stencil = (2 * lower["binned"] + xy % 2)[:, None, :] + np.array([[0,0],[2,0],[0,2],[2,2]])
                    assert ((stencil >= 0) & (stencil <= maximum)).all()
                    v = image[stencil[..., 1], stencil[..., 0]]
                    valid = (lower["binned"] == lower["mosaic"]).all(axis=1)
                    valid &= (v < p["candidateCodeExclusive"]).all(axis=1)
                    valid &= (stencil != defect).any(axis=2).all(axis=1)
                    estimates = []
                    for m, q in coords.items():
                        x, y = (q - lower[m]).T
                        weights = np.column_stack(((1-x)*(1-y), x*(1-y), (1-x)*y, x*y))
                        assert np.allclose(weights.sum(axis=1), 1) and (weights >= 0).all()
                        estimates.append((weights * v).sum(axis=1))
                    samples[i][design, radius][valid,j] = ((estimates[0]+estimates[1])/2)[valid]
                    continue
                axis = "binned" if design == "affineConsensus" else design
                grid = grids[axis]
                values = image[grid[:, 1], grid[:, 0]]
                use = (distances[axis] <= radius**2) & (values < p["candidateCodeExclusive"])
                use &= (grid != defect).any(axis=1)
                if design == "affineConsensus":
                    use &= same & (distances["mosaic"] <= radius**2)
                samples[i][design, radius][use, j] = values[use]

    groups = []
    for name, radius in designs:
        counts, predicted = [], []
        for i, saved in enumerate(samples):
            graph = saved[name, radius]
            assert np.isnan(graph[:, i]).all()
            n = np.count_nonzero(~np.isnan(graph), axis=1)
            estimates = np.full(len(n), np.nan)
            estimates[n > 0] = np.nanmedian(graph[n > 0], axis=1)
            counts.append(n)
            predicted.append(estimates)
        for first, last in p["targetRanges"]:
            for band, phase in (("all", None), *base["PARITIES"].items()):
                chosen = []
                for (xy, _), value in zip(frames, truth, strict=True):
                    mask = (value >= first) & (value < last)
                    if phase is not None:
                        mask &= (xy % 2 == phase).all(axis=1)
                    chosen.append(mask)
                for minimum in p["minimumOtherFrames"]:
                    errors, capped, frame_medians = [], [], []
                    for found, estimate, true, selected in zip(counts, predicted, truth, chosen, strict=True):
                        keep = selected & (found >= minimum)
                        ref = true[keep].astype(float)
                        delta = (estimate[keep] - ref) / ref
                        errors.extend(delta.tolist())
                        capped.extend(((low-ref)/ref).tolist())
                        if len(delta):
                            frame_medians.append(float(np.median(np.abs(delta))))
                    x = np.asarray(errors)
                    absolute = np.abs(x)
                    groups.append({
                        "model": name, "radius": radius, "minimumOtherFrames": minimum,
                        "range": [first, last], "parity": band,
                        "referenceEvents": sum(int(mask.sum()) for mask in chosen),
                        "eventsEstimated": len(x),
                        "withinFivePercent": int(np.count_nonzero(absolute <= p["descriptiveRelativeErrorLimit"])),
                        "improvedOverCensoredCode": int(np.count_nonzero(absolute < np.abs(capped))),
                        "medianSignedRelativeError": float(np.median(x)) if len(x) else None,
                        "medianAbsoluteRelativeError": float(np.median(absolute)) if len(x) else None,
                        "p90AbsoluteRelativeError": float(np.quantile(absolute, .9)) if len(x) else None,
                        "framesWithEstimates": len(frame_medians),
                        "frameMedianAbsoluteErrorRange": [min(frame_medians), max(frame_medians)] if frame_medians else None,
                    })
    for row in groups:
        assert 0 <= row["withinFivePercent"] <= row["eventsEstimated"] <= row["referenceEvents"]
    for row in (item for item in groups if item["parity"] == "all"):
        k = ("model", "radius", "minimumOtherFrames", "range")
        children = [v for v in groups if v["parity"] != "all" and all(v[i] == row[i] for i in k)]
        assert len(children) == 4
        for n in ("referenceEvents", "eventsEstimated", "withinFivePercent"):
            assert sum(v[n] for v in children) == row[n]
    pairs = []
    for low_code, high_code in p["targetRanges"]:
        for band, phase in (("all", None), *base["PARITIES"].items()):
            errors = [[], []]
            for i, saved in enumerate(samples):
                nearest, interpolated = (saved[d] for d in designs)
                values = truth[i]
                mask = (values >= low_code) & (values < high_code)
                if phase is not None:
                    mask &= (frames[i][0] % 2 == phase).all(axis=1)
                mask &= (np.isfinite(nearest).sum(axis=1) >= 3) & (np.isfinite(interpolated).sum(axis=1) >= 3)
                if mask.any():
                    for out, candidate in zip(errors, (nearest, interpolated), strict=True):
                        out.extend((np.abs(np.nanmedian(candidate[mask], axis=1) - values[mask]) / values[mask]).tolist())
            n, b = map(np.array, errors)
            assert len(n) == len(b)
            pairs.append(dict(parity=band, range=[low_code, high_code], commonEvents=len(n),
                nearestWithinFive=int((n<=.05).sum()), bilinearWithinFive=int((b<=.05).sum()),
                nearestMedianAbs=float(np.median(n)) if len(n) else None,
                bilinearMedianAbs=float(np.median(b)) if len(b) else None,
                better=int((b<n).sum()), worse=int((b>n).sum())))
    common_rows = []
    for first, last in p["targetRanges"]:
        for band, phase in (("all", None), *base["PARITIES"].items()):
            holdouts = []
            all_errors = [[], []]
            exposure_counts = []
            for i, saved in enumerate(samples):
                left, right = (saved[d] for d in designs)
                common = np.isfinite(left) & np.isfinite(right)
                assert not common[:, i].any()
                counts = common.sum(axis=1)
                values = truth[i]
                use = (values >= first) & (values < last) & (counts >= 3)
                if phase is not None:
                    use &= (frames[i][0] % 2 == phase).all(axis=1)
                if not use.any():
                    holdouts.append(dict(heldOutIndex=i, samples=0, medianAbsDifference=None))
                    continue
                errors = []
                for candidates in (left, right):
                    estimate = np.nanmedian(np.where(common[use], candidates[use], np.nan), axis=1)
                    errors.append((estimate.astype(np.float64) - values[use]) / values[use])
                for series, error in zip(all_errors, errors, strict=True):
                    series.extend(error.tolist())
                exposure_counts.extend(counts[use].tolist())
                medians = [float(np.median(np.abs(e))) for e in errors]
                holdouts.append(dict(heldOutIndex=i, samples=int(use.sum()),
                    medianAbsDifference=medians[1]-medians[0]))
            left_error, right_error = map(np.array, all_errors)
            e1, e2 = np.abs(left_error), np.abs(right_error)
            assert len(e1) == len(e2) == sum(x["samples"] for x in holdouts)
            common_rows.append(dict(parity=band, range=[first, last], commonEvents=len(e1),
                commonSourceExposuresMedian=float(np.median(exposure_counts)) if len(e1) else None,
                nearestMedianAbs=float(np.median(e1)) if len(e1) else None,
                bilinearMedianAbs=float(np.median(e2)) if len(e2) else None,
                nearestMedianSigned=float(np.median(left_error)) if len(e1) else None,
                bilinearMedianSigned=float(np.median(right_error)) if len(e2) else None,
                nearestWithinFive=int((e1<=.05).sum()), bilinearWithinFive=int((e2<=.05).sum()),
                medianNetAbsDifference=float(np.median(e2-e1)) if len(e1) else None,
                wins=int((e2<e1).sum()), losses=int((e2>e1).sum()),
                perHoldout=holdouts))
    report = {"schema": "BKL046_M8M20_SAME_SOURCE_EXPOSURES_RESULT_V1",
              "programSha256": sha(Path(__file__)), "protocolSha256": sha256(raw).hexdigest(),
              "referenceFrames": len(lights), "targetEventsPerFrame": [len(x) for x in truth],
              "realClippingRecoveryVerified": False, "nativeExecutions": 0, "scientificClosures": 0,
              "groups": groups, "matchedGroups": pairs, "sameSourceGroups": common_rows}
    with a.report.open("x", encoding="utf-8", newline="\n") as dst:
        json.dump(report, dst, indent=2, sort_keys=True, allow_nan=False)
        dst.write("\n")


if __name__ == "__main__":
    main()
