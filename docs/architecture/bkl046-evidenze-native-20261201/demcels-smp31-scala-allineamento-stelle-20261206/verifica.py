"""Test stellar-only photometric and astrometric alternatives on fixed observed SMP31 wings."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

from astropy import units as u
import numpy as np

PINS = {
    "wingScript": "964e7b5ef4b3d3cfdac3278ad7fbdf8fd75e61e9bf795add88677c55458d0eb5",
    "wingReport": "b697c9f0147b81005b63caee50292640bb336ca59199a0807461736e093b9dbd",
    "calibrationScript": "3ce5d19cc3d7d59fdb41ae9d62c97d18ae704f020d7e0d8f67f8445950964874",
    "stellarPsf": "bc39fce232626a7355280a559153f7f62620de3816b93e0cffa470f3fd199282",
    "gaia": "9ae4a38ecd64252a46882649bb48414bd8328c77eb3cc9d0b3615567d98c92f3",
}
RADII = (2.5, 3.5)


def verify(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != PINS[pin]:
        raise ValueError(f"{path.name}: fingerprint differs")
    return raw


def stars_measure(frame, stars, photo, psf):
    image, dq, wcs, _ = frame
    clean = np.where(dq == 0, image, np.nan)
    result = {}
    for name, pos in stars:
        row = {}
        try:
            row["flux"] = [
                p["netFluxPerSecond"] if p["eligibleForPhotometricComparison"] else None
                for p in photo["measure"](frame, pos, RADII)
            ]
        except ValueError:
            pass
        try:
            x, y = psf["width"](clean, wcs, pos, 0)["centroidXY"]
            row["centroid"] = wcs.pixel_to_world(x, y)
        except ValueError:
            pass
        result[name] = row
    return result


def estimate(src, dst, training, holdout):
    offsets = {}
    ratios = {}
    for name, short in src.items():
        long = dst[name]
        if "centroid" in short and "centroid" in long:
            e, n = short["centroid"].spherical_offsets_to(long["centroid"])
            offsets[name] = [e.arcsec, n.arcsec]
        if "flux" in short and "flux" in long:
            ratios[name] = [new / old if old is not None and new is not None else None
                            for old, new in zip(short["flux"], long["flux"], strict=True)]
    names = sorted(training & offsets.keys())
    tests = sorted(holdout & offsets.keys())
    if len(names) < 3 or len(tests) < 2:
        raise ValueError("Insufficient independent stellar centroid coverage")
    shift = np.median([offsets[n] for n in names], axis=0)
    held = np.array([offsets[name] for name in tests])
    flux = []
    for i, radius in enumerate(RADII):
        train = [name for name in sorted(training & ratios.keys()) if ratios[name][i] is not None]
        valid = [name for name in sorted(holdout & ratios.keys()) if ratios[name][i] is not None]
        if len(train) < 3 or len(valid) < 2:
            raise ValueError("Insufficient independent stellar photometric coverage")
        scale = float(np.median([ratios[name][i] for name in train]))
        flux.append({"radiusArcsec": radius, "scale": scale,
                     "training": {name: ratios[name][i] for name in train},
                     "holdoutFractionalResiduals": {name: ratios[name][i]/scale - 1 for name in valid}})
    return {
        "shiftEastNorthArcsec": shift.tolist(),
        "centroidTraining": {name: offsets[name] for name in names},
        "centroidHoldout": {name: offsets[name] for name in tests},
        "centroidHoldoutMedianArcsecBefore": float(np.median(np.linalg.norm(held, axis=1))),
        "centroidHoldoutMedianArcsecAfter": float(np.median(np.linalg.norm(held - shift, axis=1))),
        "photometry": flux,
    }


def compare(dst, src, pair, calibration, wing, helper, gaussian):
    reference, _ = wing["broaden"](src, np.asarray(pair["differentialPsfSkyCovarianceArcsec2"]),
                                   gaussian, helper["SOURCE"])
    east, north = calibration["shiftEastNorthArcsec"]
    fixed, v0 = helper["project_template"](dst, reference)
    shifted_sky = dst["sky"].spherical_offsets_by(-east * u.arcsec, -north * u.arcsec)
    shifted, v1 = helper["project_template"](dst | {"sky": shifted_sky}, reference)
    narrow, wide = [p["scale"] for p in calibration["photometry"]]
    if abs(narrow / pair["relativeFluxScale"] - 1) > 1e-12:
        raise ValueError("Original calibration was not reproduced")
    variants = {"original": narrow * fixed, "apertureOnly": wide * fixed,
                "shiftOnly": narrow * shifted, "apertureAndShift": wide * shifted}
    rows = []
    for inner, outer in wing["ANNULI"]:
        keep = (dst["r"] > inner) & (dst["r"] <= outer) & dst["valid"] & v0 & v1
        truth = dst["intensity"][keep]
        if len(truth) < 20 or np.linalg.norm(truth) == 0:
            raise ValueError("Insufficient fixed wing support")
        rows.append({"arcsec": [inner, outer], "pixels": int(keep.sum()),
                     **{key: wing["metrics"](truth, data[keep]) for key, data in variants.items()}})
    return rows


def main(directory, gaia, photometry, psf, mask, kernel, calibration_code,
         calibration_report, wing_code, wing_report, output):
    verify(wing_code, "wingScript")
    scopes = json.loads(verify(wing_report, "wingReport"))["cases"]
    verify(calibration_code, "calibrationScript")
    verify(psf, "stellarPsf")
    wing = runpy.run_path(str(wing_code))
    selection = runpy.run_path(str(calibration_code))["candidates"]
    selected = selection(verify(gaia, "gaia"))
    cal = json.loads(wing["checked"](calibration_report, "calibration"))
    train, test = map(set, [cal["trainingSourceIds"], cal["holdoutSourceIds"]])
    for p, key in [(photometry, "photometry"), (mask, "stamp"), (kernel, "kernel")]:
        wing["checked"](p, key)
    photo, stellar, helper, integration = (runpy.run_path(str(p)) for p in [photometry, psf, mask, kernel])
    values = json.loads(wing["checked"](directory / "riscontro.json", "detectors"))["observations"]
    targets = {row["observation"]: row for row in values}
    use = sorted({case[key] for case in scopes for key in ["short", "long"]})
    stellar_data, stamps = {}, {}
    for name in use:
        frame = photo["prepare"](directory, targets[name])
        stellar_data[name] = stars_measure(frame, selected, photo, stellar)
        stamps[name] = helper["load_short"](directory, targets[name], 1, lambda _d, _r: frame)
    pairs = {(long["observation"], short["reference"]): short
             for long in cal["longExposures"] for short in long["shortReferences"]}
    out = []
    for scope in scopes:
        src, dst = scope["short"], scope["long"]
        entry = {"long": dst, "short": src}
        try:
            model = estimate(stellar_data[src], stellar_data[dst], train, test)
            entry["stellarCalibration"] = model
            entry["wings"] = compare(stamps[dst], stamps[src], pairs[dst, src], model, wing, helper,
                                     integration["kernel"])
        except ValueError as exc:
            entry["failure"] = str(exc)
        out.append(entry)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"inputs": PINS | wing["PINS"], "nebularFit": False,
                   "scientificClosure": False, "cases": out}, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))