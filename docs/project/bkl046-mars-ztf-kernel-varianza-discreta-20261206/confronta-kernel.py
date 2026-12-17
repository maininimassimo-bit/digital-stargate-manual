"""Test finite PSF-matching kernels with controlled discrete variance on ZTF."""
import json
import math
from pathlib import Path
import runpy
import sys
import tempfile

import numpy as np
from scipy.ndimage import convolve1d, maximum_filter

BASE = "BKL046-MARS-ZTF-seeing-appaiato-20261206"
ENGINE = "465dec7c90cc707e3b538e8dfa313e000e8a1c058427948c65293095163a339f"
PRIOR = "3c56dcb10a758600abbacee1296ef4e2d21904ced017086b30fae84bd26ca165"
HALF = 12
CLEAN = np.uint16(0xffff ^ 2050)
VARIANTS = ((1, 1), (2, 2), (1, 2))


def kernel(sigma, radius):
    if not sigma:
        return np.ones(1)
    target = sigma**2
    if radius == 1:
        weights = np.array([target/2, 1-target, target/2])
    else:
        square = np.arange(-radius, radius+1, dtype=float)**2
        assert target < square.mean()
        low, high = 0.00001, 10.0
        for _ in range(60):
            mid = (low+high)/2
            weights = np.exp(-0.5*square/mid**2)
            weights /= weights.sum()
            if np.dot(square, weights) < target:
                low = mid
            else:
                high = mid
    pixels = np.arange(-radius, radius+1)
    assert np.isclose(weights.sum(), 1, atol=1e-14)
    assert np.all(weights >= 0) and np.array_equal(weights, weights[::-1])
    assert abs(float(np.dot(weights, pixels**2))-target) < 1e-13
    return weights


def paired_convolution(radius, guard):
    def apply(raw, dq, coordinates, sigma, stamp):
        margin = HALF + (guard if sigma else 0)
        x, y = map(int, coordinates)
        if not (margin <= x < raw.shape[1] - margin and margin <= y < raw.shape[0] - margin):
            return None
        data = stamp(raw, coordinates, margin)
        mask = stamp(dq, coordinates, margin)
        if not sigma:
            return data, data, mask
        finite = np.isfinite(data)
        width = 2*guard+1
        invalid_aperture = maximum_filter(~finite | ((mask & CLEAN) != 0), size=width)
        invalid_sky = maximum_filter(~finite | (mask != 0), size=width)
        weights = kernel(sigma, radius)
        filtered = convolve1d(convolve1d(np.where(finite, data, 0), weights, axis=0), weights, axis=1)
        flags = np.where(invalid_aperture, 1, np.where(invalid_sky, 2, 0)).astype(np.uint16)
        middle = np.s_[guard:-guard, guard:-guard]
        return data[middle], filtered[middle], flags[middle]
    return apply


def run(root, output):
    import hashlib
    parent = root/BASE
    prior = (parent/"riscontro.json").read_bytes()
    source = parent/"confronta-seeing.py"
    assert hashlib.sha256(prior).hexdigest() == PRIOR
    assert hashlib.sha256(source.read_bytes()).hexdigest() == ENGINE
    strict = json.loads(prior)
    scoped = runpy.run_path(str(source))
    main = scoped["main"]
    fields = []
    with tempfile.TemporaryDirectory(prefix="psf-control-") as directory:
        for index, (radius, guard) in enumerate(VARIANTS):
            main.__globals__["convolve"] = paired_convolution(radius, guard)
            main.__globals__["discrete_sigma"] = lambda sigma: sigma
            report = Path(directory)/f"case-{index}.json"
            main(root, report)
            results = json.loads(report.read_bytes())["fields"]
            for field in results:
                for control in field["controls"]:
                    control["separableKernelWeights"] = [kernel(s, radius).tolist() for s in control["kernelSigmaPixels"]]
            fields.append({"kernelRadiusPixels": radius, "guardRadiusPixels": guard, "fields": results})
    for old, narrow, wide, narrow_guarded in zip(strict["fields"], *(v["fields"] for v in fields), strict=True):
        assert len({f["field"] for f in (old, narrow, wide, narrow_guarded)}) == 1
        for v in zip(*(f["controls"] for f in (narrow, wide, narrow_guarded)), strict=True):
            a, b, c = v
            ids = lambda x: {s["id"] for s in x["stars"]}
            assert ids(b) == ids(c) and ids(b) <= ids(a)
            for s, t in zip(b["stars"], c["stars"], strict=True):
                assert (s["id"], s["skySupport"], s["ratios"][0]) == (t["id"], t["skySupport"], t["ratios"][0])
    result = {
        "schema": "BKL046_ZTF_DISCRETE_MOMENT_PSF_CONTROL_V1",
        "sourceSha256": ENGINE, "priorReportSha256": PRIOR,
        "controlledKernelVarianceOnly": True, "empiricalPsfVerified": False,
        "nativePixInsightExecution": False, "scientificAcceptanceThresholdsEstablished": False,
        "variants": fields,
    }
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, separators=(",", ":"), allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
