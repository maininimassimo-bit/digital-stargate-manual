"""Transfer the frozen M20 differential test to four archived Orion visits."""
import ast
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path
import sys


def verified(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def report_to(path, report):
    with path.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


def fit_engine(source, np):
    parsed = ast.parse(source)
    function, = [node for node in parsed.body if isinstance(node, ast.FunctionDef) and node.name == "robust_fit"]
    env = {"np": np}
    exec(compile(ast.Module(body=[function], type_ignores=[]), "<pinned robust_fit>", "exec"), env)
    return env["robust_fit"]


def main(archive, robust, runtime, output):
    root = Path(__file__).parent
    authority = "3da2439c5156d53e24b9e7f0528e1be34f9f2b81e23106337801c66c0f1b22d3"
    plan = json.loads(verified(root / "protocollo.json", authority))
    manifest = json.loads(verified(archive / "acquisizione-v3.json", plan["manifestSha256"]))
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS

    robust_fit = fit_engine(verified(robust / "misura.py", plan["robustEngineSha256"]), np)
    visits = plan["visits"]
    inputs = [row for row in manifest["inputs"] if row["field"] == "Orion"]
    roster = {(row["referenceId"], row["role"]): row for row in inputs}
    if set(roster) != {(night, role) for night in visits for role in ("science", "mask")} or len(inputs) != 8:
        raise ValueError("Orion FITS roster differs")
    images, models, zero_points = [], [], []
    for night in visits:
        planes = []
        wcs = []
        for role in ("science", "mask"):
            row = roster[night, role]
            raw = verified(archive / "ritagli" / row["path"], row["sha256"])
            if len(raw) != row["bytes"]:
                raise ValueError("FITS size differs")
            with fits.open(BytesIO(raw), memmap=False) as image:
                plane = image[0]
                header = plane.header
                if plane.data.shape != tuple(reversed(row["header"]["shape"])):
                    raise ValueError("Orion array dimensions differ")
                if role == "science":
                    if (header["FILTER"], header["BUNIT"], header["EXPTIME"]) != ("ZTF_r", "Data Value", 30.0):
                        raise ValueError("Orion units differ")
                    zero_points.append(float(header["MAGZP"]))
                planes.append(plane.data.copy())
                wcs.append(WCS(header).celestial)
        sy, sx = planes[0].shape
        sample_x, sample_y = np.meshgrid(np.linspace(0, sx - 1, 5), np.linspace(0, sy - 1, 5))
        np.testing.assert_allclose(wcs[0].pixel_to_world_values(sample_x, sample_y),
                                   wcs[1].pixel_to_world_values(sample_x, sample_y), rtol=0, atol=1e-10)
        if planes[0].shape != planes[1].shape:
            raise ValueError("Science and DQ geometry differs")
        images.append(planes)
        models.append(wcs[0])
    if not np.isfinite(zero_points).all():
        raise ValueError("Missing or non-finite MAGZP")
    scales = 10 ** ((zero_points[0] - np.array(zero_points)) / 2.5)
    step = 64
    height, width = images[0][0].shape
    grid = np.array([(x, y) for y in range(0, height - step + 1, step)
                     for x in range(0, width - step + 1, step)])
    dx, dy = np.meshgrid(np.arange(step), np.arange(step))
    centres, cells = [], []
    matched_geometry = 0
    for start in range(0, len(grid), 24):
        tile = grid[start:start+24]
        x = tile[:, 0, None, None] + dx
        y = tile[:, 1, None, None] + dy
        world = models[0].pixel_to_world_values(x, y)
        geometry = np.ones(x.shape, dtype=bool)
        usable = np.ones(x.shape, dtype=bool)
        values = []
        for model, (science, dq) in zip(models, images, strict=True):
            raw_x, raw_y = model.world_to_pixel_values(*world)
            if not (np.isfinite(raw_x) & np.isfinite(raw_y)).all():
                raise ValueError("Non-finite WCS back projection")
            u, v = np.rint(raw_x).astype(int), np.rint(raw_y).astype(int)
            geometry &= (u >= 0) & (v >= 0) & (u < dq.shape[1]) & (v < dq.shape[0])
            u, v = np.clip(u, 0, dq.shape[1]-1), np.clip(v, 0, dq.shape[0]-1)
            values.append(science[v, u].astype(float))
            usable &= (dq[v, u] == 0) & np.isfinite(values[-1])
        valid = geometry.all(axis=(1, 2))
        matched_geometry += int(valid.sum())
        for i in np.flatnonzero(valid & (usable.mean(axis=(1, 2)) >= .8)):
            support = usable[i]
            centres.append(tile[i] + step / 2)
            cells.append((x[i][support], y[i][support], np.stack([array[i][support] for array in values]) * scales[:, None]))
    anchor = np.median(centres, axis=0) if centres else np.zeros(2)
    xy = ((np.asarray(centres).reshape(-1, 2) - anchor) / 512).T
    sector = (xy[0] >= 0).astype(int) + 2 * (xy[1] >= 0).astype(int)
    counts = np.bincount(sector, minlength=4)
    report = dict(schema=plan["schema"], protocolSha256=authority, visits=visits, scales=scales.tolist(),
                  tiledCells=len(grid), commonGeometricCells=matched_geometry, strictCells=len(cells),
                  strictSectorCounts=counts.tolist(), nativeExecutions=0, scientificClosures=0)
    if len(cells) < 124 or min(counts) < 24:
        report_to(output, dict(report, supportQualified=False, fitExecuted=False))
        return

    angle = np.deg2rad(30)
    c, s = np.cos(angle), np.sin(angle)

    def ellipse(x, y, centre):
        x, y = x - centre[0], y - centre[1]
        return ((c*x+s*y)/180)**2 + ((-s*x+c*y)/80)**2

    positions = [("centre", anchor), ("offset", anchor + [256, -256])]
    apertures = {label: ellipse(*np.asarray(centres).T, centre) <= 4 for label, centre in positions}
    aperture_counts = {label: int(mask.sum()) for label, mask in apertures.items()}
    if min(aperture_counts.values()) < 6:
        report_to(output, dict(report, supportQualified=False, apertureCells=aperture_counts, fitExecuted=False))
        return

    incidence = np.zeros((6, 4))
    pairs = list(combinations(range(4), 2))
    for k, (i, j) in enumerate(pairs):
        incidence[k, i], incidence[k, j] = -1, 1
    constraints = np.vstack((np.eye(3), -np.ones((1, 3))))
    operator = incidence @ constraints
    design = np.column_stack((np.ones(len(cells)), *xy))

    def measure(signal, weights):
        values = [v if signal is None else v + weights[:, None] * signal[k]
                  for k, (_, _, v) in enumerate(cells)]
        medians = np.stack([np.median(v, axis=1) for v in values], axis=1)
        contrasts = np.array([[np.median(v[j]-v[i]) for v in values] for i, j in pairs])
        return medians, contrasts

    def correction(contrasts, multiplier):
        values = np.empty((4, len(cells)))
        for k in range(4):
            test = sector == k
            matrix = np.kron(operator, design[~test])
            coefficients, _ = robust_fit(matrix, contrasts[:, ~test].reshape(-1), multiplier)
            values[:, test] = (constraints @ coefficients.reshape(3, 3)) @ design[test].T
        np.testing.assert_allclose(values.sum(axis=0), 0, rtol=0, atol=1e-9)
        return values

    def loss(residuals):
        return np.array([[np.percentile(abs(edge[sector == k]), 90)
                          for k in range(4)] for edge in residuals])

    visit, contrasts = measure(None, None)
    arms = []
    observed = [correction(contrasts, multiplier) for multiplier in plan["arms"]]
    p90_baseline = loss(contrasts - incidence @ observed[0])
    if not (p90_baseline > 0).all():
        raise ValueError("Degenerate OLS comparison")
    for multiplier, prediction in zip(plan["arms"], observed, strict=True):
        p90 = loss(contrasts - incidence @ prediction)
        arms.append(dict(multiplier=multiplier, p90Dn=p90.tolist(),
                         maximumP90Ratio=float((p90 / p90_baseline).max()), amplitudes=[]))

    for peak in plan["peaksDn"]:
        records = [[] for _ in arms]
        for label, pos in positions:
            aperture = apertures[label]
            signal = [peak * np.exp(-.5 * ellipse(x, y, pos)) for x, y, _ in cells]
            for host in (-1, 0, 1, 2, 3):
                weights = np.ones(4) if host < 0 else np.eye(4)[host]
                injected, edges = measure(signal, weights)
                before = (injected - visit)[:, aperture].sum(axis=1)
                for arm, prediction, bucket in zip(arms, observed, records, strict=True):
                    corrected = correction(edges, arm["multiplier"])
                    after = ((injected - corrected) - (visit - prediction))[:, aperture].sum(axis=1)
                    np.testing.assert_allclose(after.sum(), before.sum(), rtol=0, atol=1e-9)
                    if host < 0:
                        np.testing.assert_allclose(after, before, rtol=0, atol=1e-9)
                        np.testing.assert_allclose(edges, contrasts, rtol=0, atol=1e-9)
                        continue
                    if before[host] <= 0:
                        raise ValueError("Degenerate injection aperture")
                    response = after / before[host]
                    retained = float(response[host])
                    leakage = float(np.max(np.abs(np.delete(response, host))))
                    bucket.append(dict(position=label, visit=host, retention=retained, leakage=leakage,
                                       passes=retained >= .9 and leakage <= .05))
        for arm, tests in zip(arms, records, strict=True):
            arm["amplitudes"].append(dict(peakDn=peak, minimumRetention=min(t["retention"] for t in tests),
                                          maximumLeakage=max(t["leakage"] for t in tests), tests=tests,
                                          allThresholdsMet=arm["maximumP90Ratio"] <= 1.1 and all(t["passes"] for t in tests)))
    report_to(output, dict(report, supportQualified=True, apertureCells=aperture_counts,
                           commonSkyVerified=True, fitExecuted=True, arms=arms))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
