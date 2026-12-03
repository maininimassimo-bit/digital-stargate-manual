import json
from hashlib import file_digest, sha256
from pathlib import Path
import sys


def main(root, runtime, protocol, destination):
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits

    spec = json.loads(protocol.read_bytes())
    obs = root / "BKL046-N11B-ACS-PSF-DQ-20261203"
    manifest = (obs / "acquisizione.json").read_bytes()
    if sha256(manifest).hexdigest() != spec["manifestSha256"]:
        raise ValueError("Pinned FLC manifest differs")
    inputs = [p for p in json.loads(manifest)["products"] if p["band"] in spec["filters"]]
    if len(inputs) != 8:
        raise ValueError("Unexpected FLC cohort")

    def fit_residual(data, err, good, clip, design):
        keep = good.copy()
        for _ in range(3):
            beta, _, rank, _ = np.linalg.lstsq(design[keep] / err[keep, None],
                                               data[keep] / err[keep], rcond=None)
            if rank != 3:
                raise ValueError("Plane fit lost rank")
            standardized = (data - design @ beta) / err
            center = np.median(standardized[keep])
            mad = 1.4826 * np.median(np.abs(standardized[keep] - center))
            if not np.isfinite(mad) or mad <= 0:
                raise ValueError("Residual has no usable spread")
            keep = good & (np.abs(standardized - center) <= clip * mad)
        return standardized, keep, float(mad)

    def products(z, ok):
        result = {}
        for dy, dx in spec["lags"]:
            height, width = z.shape
            iy, jy = max(0, -dy), max(0, dy)
            ix, jx = max(0, -dx), max(0, dx)
            ny, nx = height - abs(dy), width - abs(dx)
            from_, to = np.s_[iy:iy+ny, ix:ix+nx], np.s_[jy:jy+ny, jx:jx+nx]
            valid = ok[from_] & ok[to]
            a, b = z[from_][valid], z[to][valid]
            result[f"{dy},{dx}"] = [int(a.size), float(np.corrcoef(a, b)[0, 1])]
        cells = [z[i::2, j::2] for i in range(2) for j in range(2)]
        acceptable = np.logical_and.reduce([ok[i::2, j::2] for i in range(2) for j in range(2)])
        grouped = np.stack([cell[acceptable] for cell in cells])
        marginal = np.var(grouped, axis=1, ddof=1).sum()
        return dict(lags=result, apertureVarianceRatio=float(np.var(grouped.sum(axis=0), ddof=1) / marginal),
                    fullBlocks=int(acceptable.sum()))

    def summary(values):
        return [float(x) for x in np.quantile(values, [0.1, 0.5, 0.9])]

    def read_section(hdu, index):
        return (np.asarray(hdu.section[index], dtype=np.float64) * hdu.header.get("BSCALE", 1)
                + hdu.header.get("BZERO", 0))

    size = spec["tilePixels"]
    y, x = np.mgrid[:size, :size] / size
    design = np.stack([np.ones_like(x), x - .5, y - .5], axis=-1)
    rng = np.random.default_rng(spec["seed"])
    reports = []
    for item in inputs:
        path = obs / "flc" / item["name"]
        with path.open("rb") as stream:
            actual = file_digest(stream, "sha256").hexdigest()
        if actual != item["sha256"] or path.stat().st_size != item["byteLength"]:
            raise ValueError(f"FLC pin differs: {path.name}")
        with fits.open(path, memmap=True, do_not_scale_image_data=True) as hd:
            for chip in (1, 2):
                sci, err, dq = (hd[key, chip] for key in ("SCI", "ERR", "DQ"))
                if sci.header["BUNIT"].strip().upper() != "ELECTRONS":
                    raise ValueError("Unexpected SCI unit")
                nrow, ncol = sci.shape
                coords = [(int(yy), int(xx))
                          for yy in np.linspace(80, nrow - size - 80, 8, dtype=int)
                          for xx in np.linspace(80, ncol - size - 80, 8, dtype=int)]
                tiles = {str(clip): [] for clip in spec["clipMad"]}
                dropped = []
                for yy, xx in coords:
                    index = np.s_[yy:yy + size, xx:xx + size]
                    data, sigma, flags = [read_section(hdu, index) for hdu in (sci, err, dq)]
                    good = (flags == 0) & np.isfinite(data) & np.isfinite(sigma) & (sigma > 0)
                    if good.mean() < .90:
                        dropped.append([yy, xx])
                        continue
                    control = rng.standard_normal(good.shape) * sigma
                    for clip in spec["clipMad"]:
                        z, ok, scatter = fit_residual(data, sigma, good, clip, design)
                        iid, iidok, _ = fit_residual(control, sigma, good, clip, design)
                        # Apply the same observed mask to the independent-noise comparison.
                        common = ok & iidok
                        tiles[str(clip)].append(dict(origin=[yy, xx], robustScatter=scatter,
                                                     observed=products(z, common), iid=products(iid, common)))
                outcomes = {}
                for clip, rows in tiles.items():
                    if len(rows) < 20:
                        raise ValueError("Insufficient independent detector tiles")
                    quiet = sorted(rows, key=lambda row: row["robustScatter"])[:len(rows)//2]
                    cohorts = {}
                    for label, cohort in (("all", rows), ("lowerHalfScatter", quiet)):
                        cohorts[label] = dict(
                            count=len(cohort),
                            scatter=summary([row["robustScatter"] for row in cohort]),
                            **{key: dict(
                                apertureVarianceRatio=summary([row[key]["apertureVarianceRatio"] for row in cohort]),
                                lags={lag: summary([row[key]["lags"][lag][1] for row in cohort])
                                      for lag in cohort[0][key]["lags"]})
                               for key in ("observed", "iid")})
                    outcomes[clip] = dict(cohorts=cohorts, tiles=rows)
                reports.append(dict(file=item["name"], band=item["band"], visit=item["visit"], chip=chip,
                                    rejectedTiles=dropped, outcomes=outcomes))
    result = dict(protocolSha256=sha256(protocol.read_bytes()).hexdigest(), files=reports,
                  scientificClosures=0, executedPixInsight=False)
    with destination.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
