"""Predict the observed wings of saturated SMP31 exposures from stellar calibrations."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import numpy as np
from scipy.signal import fftconvolve

PINS = {
    "detectors": "532194c15c22f6fb48262a9f007b8957b798ec124f6f72f791a784d4d07c6bbd",
    "calibration": "5da789d5a16efcaeed87b8177dd6dc90bb5ec89034f72583285e851dca5398e9",
    "photometry": "5784037834a7fc4d08176d0a069cfe2aa2fde1db09f61f43cc6b9a42ab7ecb6a",
    "stamp": "a4e877c8ba7cee9e41cc4821007fa85b3c0e5787ac5ea809a390c897045fd220",
    "kernel": "32c91786cfc2188b08e34a439da6e27d4d9a478eb6f705a763720ccf70136b26",
}
ANNULI = ((1.5, 2.5), (2.5, 3.5), (1.5, 3.5))


def checked(path, key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != PINS[key]:
        raise ValueError(f"{path.name}: fingerprint differs")
    return raw


def broaden(stamp, covariance, gaussian, source):
    wcs = stamp["wcs"]
    x, y = map(float, wcs.world_to_pixel(source))
    p = wcs.pixel_to_world(x, y)
    e = p.spherical_offsets_to(wcs.pixel_to_world(x + 1, y))
    n = p.spherical_offsets_to(wcs.pixel_to_world(x, y + 1))
    inverse = np.linalg.inv([[e[0].arcsec, n[0].arcsec], [e[1].arcsec, n[1].arcsec]])
    kernel = gaussian(inverse @ covariance @ inverse.T)
    mass = fftconvolve(stamp["valid"].astype(float), kernel, mode="same")
    covered = mass >= .995
    signal = fftconvolve(np.where(stamp["valid"], stamp["intensity"], 0), kernel, mode="same")
    signal = np.divide(signal, mass, out=np.zeros_like(signal), where=covered)
    return stamp | {"valid": covered, "intensity": signal}, list(kernel.shape)


def metrics(truth, predicted):
    err = predicted - truth
    return {
        "observedCountsPerSecond": float(truth.sum()),
        "predictedCountsPerSecond": float(predicted.sum()),
        "fractionalIntegratedBias": float(err.sum() / truth.sum()) if truth.sum() > 0 else None,
        "relativeL2": float(np.linalg.norm(err) / np.linalg.norm(truth)),
    }


def compare(target, ref, pair, helper, gaussian):
    response, shape = broaden(ref, np.asarray(pair["differentialPsfSkyCovarianceArcsec2"]),
                              gaussian, helper["SOURCE"])
    before, initial = helper["project_template"](target, ref)
    after, smoothed = helper["project_template"](target, response)
    scale = pair["relativeFluxScale"]
    entries = []
    for inner, outer in ANNULI:
        region = (target["r"] > inner) & (target["r"] <= outer)
        observed = region & target["valid"]
        keep = observed & initial & smoothed
        truth = target["intensity"][keep]
        out = {"arcsec": [inner, outer], "geometricPixels": int(region.sum()),
               "observedDqZero": int(observed.sum()), "comparedPixels": int(keep.sum())}
        if len(truth) < 20 or np.linalg.norm(truth) == 0:
            out["failure"] = "Insufficient matched observed signal"
        else:
            out["unbroadened"] = metrics(truth, scale * before[keep])
            out["broadened"] = metrics(truth, scale * after[keep])
        entries.append(out)
    return {"long": target["obs"], "short": ref["obs"], "scale": scale,
            "kernelShape": shape, "annuli": entries}


def main(directory, calibration, photometry, stamp_code, kernel_code, output):
    values = json.loads(checked(directory / "riscontro.json", "detectors"))["observations"]
    cal = json.loads(checked(calibration, "calibration"))
    for location, key in [(photometry, "photometry"), (stamp_code, "stamp"), (kernel_code, "kernel")]:
        checked(location, key)
    helper = runpy.run_path(str(stamp_code))
    gaussian = runpy.run_path(str(kernel_code))["kernel"]
    prepare = runpy.run_path(str(photometry))["prepare"]
    rows = {row["observation"]: row for row in values}

    def stamp(name):
        return helper["load_short"](directory, rows[name], 1, prepare)

    refs = {row["observation"]: stamp(row["observation"]) for row in cal["shortExposures"]}
    cases = []
    for entry in cal["longExposures"]:
        target = stamp(entry["observation"])
        for pair in entry["shortReferences"]:
            if pair.get("positiveBroadeningOnlyCompatible") and "relativeFluxScale" in pair:
                cases.append(compare(target, refs[pair["reference"]], pair, helper, gaussian))
    if len(cases) != 17 or len({case["long"] for case in cases}) != 8:
        raise ValueError("Unexpected coverage for locked calibration")
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"schema": "BKL046_SMP31_OBSERVED_LONG_WING_TEST_V1", "inputs": PINS,
                   "skyAnnulusArcsec": [5, 7], "registration": "Native celestial WCS, bilinear projection",
                   "nebularGainOrShiftFitted": False, "nativeSaturatedCoreRecovered": False,
                   "scientificClosure": False, "cases": cases}, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))