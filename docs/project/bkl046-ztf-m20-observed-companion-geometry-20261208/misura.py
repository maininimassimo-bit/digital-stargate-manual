"""Measure geometry-model sensitivity in observed ZTF source pairs."""

from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return data


def fit_models(q, cols, pixels, px, py, support, patch, x, y, centers, origin, empirical, plan):
    np = q["np"]
    direction = np.array([x[1] - x[0], y[1] - y[0]])
    direction /= np.linalg.norm(direction)
    grid = np.arange(empirical.shape[0]) - (empirical.shape[0] - 1) / 2
    assert empirical.shape == (23, 23)
    designs = {}
    mass_failures = 0
    for width in plan["widths"]:
        if width == 1:
            kernel = empirical
        else:
            coords = grid / width
            first = np.stack([np.interp(coords, grid, row, left=0, right=0) for row in empirical])
            array = np.stack([np.interp(coords, grid, row, left=0, right=0) for row in first.T]).T
            kernel = array / array.sum()
        for offset in plan["offsets"]:
            shift = np.array([x[1], y[1]]) - centers[1] + offset * direction
            try:
                weights = q["shifted_weights"](kernel, *shift)
            except ValueError as exc:
                if str(exc) != "Shifted PSF loses too much modeled flux":
                    raise
                mass_failures += 1
                continue
            layer = np.zeros(support.shape)
            layer[patch] = weights
            design = cols.copy()
            design[:, 1] = layer[support]
            designs[offset, width] = design
    assert np.array_equal(designs[0, 1], cols)
    folds = []
    parity = (px[support] + py[support] + sum(origin)) % 2
    for side in (0, 1):
        train = parity == side
        scores = {}
        for parameters, design in designs.items():
            coef, _, rank, _ = np.linalg.lstsq(design[train], pixels[train], rcond=None)
            if rank != 5:
                continue
            error = pixels - design @ coef
            scores[parameters] = (float(np.mean(error[train] ** 2)),
                                  float(np.mean(error[~train] ** 2)), float(coef[0]))
        baseline = scores[0, 1]
        best = min(scores, key=lambda p: (scores[p][0], abs(p[0]), abs(p[1] - 1), p))
        offset, width = best
        selected = scores[best]
        folds.append(dict(offset=offset, width=width, trainPixels=int(train.sum()),
                          trainMse=selected[0], heldMse=selected[1], nominalHeldMse=baseline[1],
                          faintFlux=selected[2], nominalFaintFlux=baseline[2],
                          offsetBoundary=abs(offset) == max(plan["offsets"]),
                          widthBoundary=width in (min(plan["widths"]), max(plan["widths"]))))
    return dict(models=len(designs), massFailures=mass_failures, folds=folds)


def main(root, baseline, args, output):
    plan = json.loads(pinned(root / "protocollo.json", "0661a4ac15481ab31d2bf90bfe32ddb2558587905d3c0eafb40eb59595fe666f"))
    script = baseline / "verifica.py"
    source = pinned(script, plan["baselineCode"]).decode()
    expected = json.loads(pinned(baseline / "riscontro.json", plan["baselineReport"]))
    pinned(baseline / "protocollo.json", plan["baselinePlan"])
    temp = output.with_suffix(".baseline.json")
    records = []
    hook = "    one = np.linalg.pinv(cols[:, [0, 2, 3, 4]])"
    assert source.count(hook) == 1

    def capture(q, row, visit, cols, pixels, px, py, support, patch, x, y, centers, lo, empirical):
        detail = fit_models(q, cols, pixels, px, py, support, patch, x, y, centers, lo, empirical, plan)
        records.append(dict(visit=visit["ref"], faint=row["faint"], bright=row["bright"],
                            separation=row["separation"], strictIsolated=row["strictIsolated"], **detail))

    scope = dict(__name__="observed_geometry_replay", __file__=str(script), capture=capture)
    inject = "    capture(q, row, visit, cols, pixels, px, py, support, patch, x, y, centers, lo, empirical)\n"
    exec(compile(source.replace(hook, inject + hook), str(script), "exec"), scope)
    scope["main"]([str(arg) for arg in args], temp)
    assert json.loads(temp.read_bytes()) == expected

    expected_keys = {(visit, row["faint"]) for visit, fits in expected["fits"].items()
                     for row, fit in zip(expected["candidates"], fits, strict=True) if fit["status"] == "OK"}
    assert len(records) == len(expected_keys) == 287
    assert {(row["visit"], row["faint"]) for row in records} == expected_keys
    assert all(fold["nominalHeldMse"] > 0 for row in records for fold in row["folds"])

    report = dict(schema="BKL046_ZTF_M20_OBSERVED_COMPANION_SHIFT_WIDTH_V1",
                  baselineExact=True, baselineStatuses=dict(Counter(
                      fit["status"] for fits in expected["fits"].values() for fit in fits)),
                  protocolSha256="0661a4ac15481ab31d2bf90bfe32ddb2558587905d3c0eafb40eb59595fe666f", nativeExecutions=0, scientificClosures=0,
                  empiricalPhysicalWidthVerified=False, referenceAstrometryVerified=False,
                  records=records)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(Path(__file__).parent, Path(sys.argv[1]), tuple(map(Path, sys.argv[2:-1])), Path(sys.argv[-1]))