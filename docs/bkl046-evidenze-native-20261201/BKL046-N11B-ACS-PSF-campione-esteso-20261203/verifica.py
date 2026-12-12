import json
from hashlib import sha256
from pathlib import Path
import sys


def main():
    directory, runtime, support, archive = map(Path, sys.argv[1:])
    previous = archive / "BKL046-N11B-ACS-allineamento-visite-20261203"
    loader = previous / "verifica.py"
    source = loader.read_bytes()
    if sha256(source).hexdigest() != "2d510ad05aaa905f7d8514fcba611fbd9292cc2b8953b082870a31b20684c4ea":
        raise ValueError("Frozen loader changed")
    raw = (previous / "riscontro.json").read_bytes()
    if sha256(raw).hexdigest() != "aec162df9f89bf64df9e9dcc913a999721a7d48d022a98c950a5ce0932f73890":
        raise ValueError("Frozen alignment changed")
    shift = json.loads(raw)["shiftReferencePixels"]
    prefix, _ = source.decode().split("    def highpass(image,mask):", 1)
    ns = {"__file__": str(loader)}
    args = sys.argv
    try:
        sys.argv = [str(loader), str(directory), str(runtime), str(support), str(archive)]
        exec(compile(prefix + "    return locals()\n", str(loader), "exec"), ns)
        inputs = ns["main"]()
    finally:
        sys.argv = args

    np = inputs["np"]
    from scipy.ndimage import gaussian_filter, maximum_filter
    from scipy.optimize import least_squares

    reference = inputs["reference"]
    images = inputs["source_images"]
    reference_data = images["01", "F550M"][1]
    detail = reference_data - gaussian_filter(reference_data, 3.)
    peaks = np.argwhere((detail == maximum_filter(detail, size=17)) & (detail > 0))
    peaks = [(int(y), int(x)) for y, x in peaks if 18 <= y < 398 and 18 <= x < 398]
    peaks = sorted(peaks, key=lambda point: detail[point], reverse=True)
    total_positive_peaks = len(peaks)
    peaks = peaks[:300]
    grid_y, grid_x = np.mgrid[-5:6, -5:6]
    fits_grid = grid_x**2 + grid_y**2 <= 25
    xx, yy = grid_x[fits_grid], grid_y[fits_grid]

    def measure(wcs, image, mask, sky):
        px, py = map(float, wcs.world_to_pixel(sky))
        x, y = round(px), round(py)
        if not (5 <= x < image.shape[1] - 5 and 5 <= y < image.shape[0] - 5):
            return None
        values = image[y + yy, x + xx]
        if not (np.isfinite(values).all() and mask[y + yy, x + xx].all()):
            return None
        sky_values = values[xx**2 + yy**2 >= 16]
        bg = float(np.median(sky_values))
        scale = max(float(values.max() - bg), 1e-12)
        signal = (values - bg) / scale

        def residual(p):
            level, slope_x, slope_y, amp, cx, cy, log_x, log_y, z = p
            sx, sy, rho = np.exp(log_x), np.exp(log_y), np.tanh(z)
            u, v = (xx - cx) / sx, (yy - cy) / sy
            peak = np.exp(-0.5 * (u*u - 2*rho*u*v + v*v) / (1 - rho*rho))
            return level + slope_x*xx + slope_y*yy + amp*peak - signal

        fit = least_squares(
            residual, [0, 0, 0, 1, px - x, py - y, 0, 0, 0],
            bounds=([-1, -.5, -.5, .15, -2.5, -2.5, -.8, -.8, -1.1],
                    [1, .5, .5, 5, 2.5, 2.5, 1.15, 1.15, 1.1]),
            max_nfev=160, loss="soft_l1", f_scale=.04,
        )
        _, _, _, amp, cx, cy, log_x, log_y, z = fit.x
        noise = float(np.sqrt(np.mean(fit.fun**2)))
        sx, sy, rho = np.exp(log_x), np.exp(log_y), np.tanh(z)
        covariance = np.array([[sx*sx, rho*sx*sy], [rho*sx*sy, sy*sy]])
        minor, major = 2.354820045 * .05 * np.sqrt(np.linalg.eigvalsh(covariance))
        if (not fit.success or np.any(fit.active_mask) or
                np.hypot(x + cx - px, y + cy - py) > 1.7 or
                noise > .09 or amp < 12*noise or minor < .045 or major > .24 or major/minor > 2.2):
            return None
        return [float(minor), float(major), float(np.sqrt(minor*major)), noise]

    records = []
    for y, x in peaks:
        coords = {"01": reference.pixel_to_world(x, y),
                  "02": reference.pixel_to_world(x + shift[0], y + shift[1])}
        measures = {
            f"{visit}-{band}": measure(wcs, image, mask, coords[visit])
            for (visit, band), (wcs, image, mask, _) in images.items()
        }
        records.append(dict(x=x, y=y, measures=measures))

    baseline_bytes = (archive / "BKL046-N11B-ACS-diagnostica-PSF-20261203" / "riscontro.json").read_bytes()
    if sha256(baseline_bytes).hexdigest() != "bc4fee78c5b6e5d5eccf9fdba8caab897db99c9885077998aea44bb0e655d166":
        raise ValueError("Frozen 50-source analysis changed")
    baseline = json.loads(baseline_bytes)
    for former, current in zip(baseline["records"], records[:50], strict=True):
        if (former["x"], former["y"]) != (current["x"], current["y"]):
            raise ValueError("Reference source selection changed")
        for key in former["measures"]:
            a, b = former["measures"][key], current["measures"][key]
            if (a is None) != (b is None):
                raise ValueError("Reference source acceptance changed")
            if a is not None:
                np.testing.assert_allclose(a, b, atol=1e-10, rtol=1e-8)

    keys = sorted(records[0]["measures"])
    common = [record for record in records if all(record["measures"].values())]
    bands = {}
    for key in keys:
        available = [record["measures"][key][2] for record in records if record["measures"][key]]
        matched = [record["measures"][key][2] for record in common]
        bands[key] = dict(
            accepted=len(available),
            medianFwhmArcsec=float(np.median(available)) if available else None,
            commonMedianFwhmArcsec=float(np.median(matched)) if matched else None,
        )
    ranks = {(record["x"],record["y"]): rank for rank,record in enumerate(records,1)}
    stratum = {}
    for lo,hi in ((1,50),(51,100),(101,200),(201,300)):
        group = records[lo-1:hi]
        stratum[f"{lo}-{hi}"] = dict(candidates=len(group), commonAllImages=sum(
            all(record["measures"].values()) for record in group))
    result = dict(
        schema="BKL046_N11B_ACS_COMPACT_SOURCE_EXPANDED_V1",
        totalPositivePeaks=total_positive_peaks, referenceSourcesReproduced=50, strata=stratum,
        allBandAcceptedRanks=[ranks[(record["x"],record["y"])] for record in common],
        candidates=len(records), common=len(common), bands=bands, records=records,
        psfMatchingPerformed=False, physicalFluxQualified=False, nativeExecutions=0,
    )
    with (directory / "riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps({key: value for key, value in result.items() if key != "records"}))


if __name__ == "__main__":
    main()
