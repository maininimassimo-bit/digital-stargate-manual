"""Measure sensitivity of paired Square flux to the sky annulus and statistic."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PIN = "4e2327d3037e59dcad5c110547b3421afc7746e375853a21c3a17aac4f228f56"
PREVIOUS = Path(__file__).parent.parent / "BKL046-CFA-M42-Square-flusso-appaiato-20261205/verifica.py"


def compare(np, small, full, aperture, sky, held):
    del sky
    radii = np.arange(-79, 80, 2, dtype=float) * .25
    x, y = np.meshgrid(radii, radii)
    radius = (x*x+y*y).ravel()
    variants = {"median_13_19": (13, 19, np.median), "median_10_13": (10, 13, np.median),
                "median_16_19": (16, 19, np.median), "mean_13_19": (13, 19, np.mean)}
    result = {}
    for channel, index in zip("RGB", range(3), strict=True):
        a, w = small[0][:, index], small[1][:, index]
        b, v = full[0][:, index], full[1][:, index]
        common = (w > 1e-14) & (v > 1e-14)
        estimates = {}
        for name, (lower, upper, background) in variants.items():
            annulus = (radius >= lower**2) & (radius <= upper**2)
            estimates[name] = values = {}
            for source in np.flatnonzero(held):
                crop = common[source] & aperture
                bg = common[source] & annulus
                if crop.sum() < .98 * aperture.sum() or bg.sum() < .98 * annulus.sum():
                    continue
                m = (a[source, crop] / w[source, crop] - background(a[source, bg] / w[source, bg])).sum()
                n = (b[source, crop] / v[source, crop] - background(b[source, bg] / v[source, bg])).sum()
                if np.isfinite(m) and np.isfinite(n) and m > 0 and n > 0:
                    values[source] = 100 * (m / n - 1)
        shared = sorted(set.intersection(*(set(values) for values in estimates.values())))
        if not shared:
            raise ValueError(f"No common eligible cohort for {channel}")
        ref = np.asarray([estimates["median_13_19"][source] for source in shared])
        result[channel] = {"sharedSources": len(shared), "variants": {}}
        for name, values in estimates.items():
            paired = np.asarray([values[source] for source in shared])
            result[channel]["variants"][name] = {
                "eligibleSources": len(values),
                "maxAbsPercentOnShared": float(np.max(np.abs(paired))),
                "medianSignedPercentOnShared": float(np.median(paired)),
                "maxDifferenceFromBaselinePercentagePoints": float(np.max(np.abs(paired-ref))),
                "signFlipsFromBaseline": int(np.count_nonzero(paired*ref < 0)),
            }
    return result


def main():
    raw = PREVIOUS.read_bytes()
    if sha256(raw).hexdigest() != PIN:
        raise ValueError("Pinned prior analysis differs")
    output = Path(sys.argv[-1])
    scratch = output.with_suffix(".intermediate")
    sys.argv[-1] = str(scratch)
    scope = {"__file__": str(PREVIOUS), "__name__": "pinned_flux_geometry"}
    exec(compile(raw, str(PREVIOUS), "exec"), scope)
    scope["quantify"] = compare
    scope["main"]()
    previous_report = json.loads(scratch.read_bytes())
    report = {"schema": "BKL046_M42_SQUARE_SKY_SENSITIVITY_V1",
              "previousMethodSha256": PIN, "frames": previous_report["frames"],
              "heldSources": previous_report["heldSources"], "results": previous_report["results"],
              "flatApplied": False, "scientificClosures": 0}
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")
    scratch.unlink()


if __name__ == "__main__":
    main()