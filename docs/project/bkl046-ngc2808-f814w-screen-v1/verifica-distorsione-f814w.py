"""Compare affine and quadratic Gaia registration on identical held-out stars."""
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys

base = Path(__file__).resolve().parent
cn = Path(r"O:\BKL046-NGC104-controlli-positivi-v1")
astro = run_path(str(cn / "verifica-astrometria.py"))
np, fits, WCS, Time = (astro[k] for k in ("np", "fits", "WCS", "Time"))
centroid = astro["astro"]["centroid"]


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def anchors(pos, sci, err, dq, mag, ruwe, cfg):
    lo, hi = cfg["anchorGmag"]
    eligible = (mag >= lo) & (mag <= hi) & (ruwe <= cfg["maximumRuWe"])
    finite = np.isfinite(pos).all(axis=1)
    within = (pos[:, 0] >= 8) & (pos[:, 0] < sci.shape[1] - 8)
    within &= (pos[:, 1] >= 8) & (pos[:, 1] < sci.shape[0] - 8)
    complete = pos[finite]
    join = []
    for i in np.flatnonzero(eligible & finite & within):
        p = pos[i]
        if np.count_nonzero(np.sum((complete - p)**2, axis=1) <
                            cfg["minimumNeighborSeparationPx"]**2) != 1:
            continue
        measured = centroid(sci, err, dq, p, cfg)
        if measured is not None:
            join.append((p, measured))
    return np.asarray(join).transpose(1, 0, 2)


def model(pos, measured, initial, degree, cfg):
    x, y = (pos / 4096).T
    columns = [np.ones(len(x)), x, y]
    if degree == 2:
        columns.extend([x*x, x*y, y*y])
    matrix = np.column_stack(columns)
    train = initial.copy()
    diff = measured - pos
    for _ in range(4):
        coef, _, rank, _ = np.linalg.lstsq(matrix[train], diff[train], rcond=None)
        if rank != matrix.shape[1]:
            raise ValueError("Rank deficient fit")
        residual = np.linalg.norm(diff - matrix @ coef, axis=1)
        keep = train & (residual <= max(.5, 4*np.median(residual[train])))
        if keep.sum() < cfg["minTraining"] or np.array_equal(keep, train):
            break
        train = keep
    coef, _, rank, _ = np.linalg.lstsq(matrix[train], diff[train], rcond=None)
    if rank != matrix.shape[1]:
        raise ValueError("Rank deficient final fit")
    residual = np.linalg.norm(diff[~initial] - matrix[~initial] @ coef, axis=1)
    p90 = float(np.quantile(residual, .9))
    return dict(train=int(train.sum()), holdout=len(residual), p90=p90,
                passes=p90 <= cfg["maximumHoldoutP90Px"], coefficients=coef.tolist())


def main():
    verify = sys.argv[1:] == ["--verify"]
    if sys.argv[1:] and not verify:
        raise ValueError("Unsupported arguments")
    previous = base / "riscontro-carica-f814w.json"
    data = json.loads(previous.read_bytes())
    cfg = data["effectiveProtocol"]
    _, values = astro["catalogue"](base / "gaia-ngc2808.csv", cfg)
    footprint = base / "riscontro-impronte-f814w.json"
    if sha(footprint) != data["inputFootprintsSha256"]:
        raise ValueError("Changed footprint report")
    files = json.loads(footprint.read_bytes())["files"]
    rows = []
    for root, meta in files.items():
        path = base / "flc" / meta["file"]
        if sha(path) != meta["sha256"]:
            raise ValueError("Changed exposure")
        with fits.open(path, memmap=False) as h:
            epoch = float(Time(h[0].header["EXPSTART"], format="mjd", scale="utc").tcb.jyear)
            ra, dec, g, ru = astro["sky"](values, epoch)
            for ext in (1, 2):
                sci, err, dq = (h[key, ext] for key in ("SCI", "ERR", "DQ"))
                chip = str(sci.header["CCDCHIP"])
                wcs = WCS(sci.header, fobj=h)
                pos = np.array(wcs.all_world2pix(ra, dec, 0, quiet=True)).T
                ref, measured = anchors(pos, sci, err, dq, g, ru, cfg)
                initial = (np.floor(ref/cfg["tilePx"]).astype(int).sum(axis=1) % 2) == 0
                if initial.sum() < cfg["minTraining"] or (~initial).sum() < cfg["minHoldout"]:
                    raise ValueError("Insufficient held-out anchors")
                affine = model(ref, measured, initial, 1, cfg)
                quadratic = model(ref, measured, initial, 2, cfg)
                prior = data["astrometry"][root][chip]
                expected = prior["holdoutP90Px"]
                if abs(affine["p90"] - expected) > 1e-12 or affine["holdout"] != prior["holdout"]:
                    raise ValueError(f"Baseline differs: {root}/{chip}")
                rows.append(dict(root=root, chip=chip, affine=affine, quadratic=quadratic))
    result = dict(priorReportSha256=sha(previous), footprintSha256=sha(footprint),
                  sameHoldout=True, baselineReproduced=True, maximumP90Px=cfg["maximumHoldoutP90Px"],
                  rows=rows, photometryMeasured=False, scientificClosures=0)
    body = (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    path = base / "riscontro-distorsione-f814w.json"
    if verify:
        if path.read_bytes() != body:
            raise ValueError("Replay differs")
    else:
        with path.open("xb") as f:
            f.write(body)
    print(json.dumps([[r["root"], r["chip"], r["affine"]["p90"],r["quadratic"]["p90"]] for r in rows]))


if __name__ == "__main__":
    main()
