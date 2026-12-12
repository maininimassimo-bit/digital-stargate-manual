"""Test prior recovery methods on an independent nebular morphology, SMP34."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

from astropy.coordinates import SkyCoord
from astropy import units as u
import numpy as np

PINS = {
    "recovery": "a11449d2b9f89b57c6c9e2e72f5ebd82e8a8b92409d08fe0cf0995fe7606a446",
    "selection": "4fbe79b5ad929cde3eb059a369f4be95fdced0f74c9b3ab8ed8d453520df78d4",
    "selected": "97491cb14aa712f379055c7b2de9b9f504d939782d563de13061d85b0228e424",
    "catalog": "ed471bf59365933b276185550549876b774df3f3e50089d4c01b9c5c21983937",
    "controlDetectors": "91ef1fd9ccb4f83b5c64d1a363eded6c3ed70d64826c164d82b2dffe5d0dd0ad",
}
RADII = (1.5, 2.5, 3.5)


def verify(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != PINS[pin]:
        raise ValueError(f"{path.name}: fingerprint differs")
    return raw


def stamp(frame, source):
    image, dq, wcs, seconds = frame
    x, y = map(float, wcs.world_to_pixel(source))
    xx, yy = np.meshgrid(round(x)+np.arange(-35,36), round(y)+np.arange(-35,36))
    ny, nx = image.shape
    if xx.min() < 0 or yy.min() < 0 or xx.max() >= nx or yy.max() >= ny:
        raise ValueError("Detector margin too small")
    sky = wcs.pixel_to_world(xx, yy)
    r = source.separation(sky).arcsec
    values = image[yy, xx]
    valid = (dq[yy,xx] == 0) & np.isfinite(values)
    bg = values[valid & (r >= 5) & (r <= 7)]
    if len(bg) < 400:
        raise ValueError("Insufficient independent local sky")
    weights = np.zeros((len(RADII), *xx.shape))
    steps = (np.arange(5)+.5)/5-.5
    for i in steps:
        for j in steps:
            radius = source.separation(wcs.pixel_to_world(xx+i, yy+j)).arcsec
            weights += radius < np.asarray(RADII)[:, None, None]
    weights /= len(steps)**2
    return {"wcs": wcs, "sky": sky, "r": r, "intensity": (values-np.median(bg))/seconds,
            "valid": valid, "firstPixel": [int(xx.min()), int(yy.min())], "weights": weights}


def controls(control_dir, manifest, selected_file, catalog, select, photo, stellar, align, recovery):
    field, = [r for r in manifest["reports"] if r["target"] == "LMC-SMP-34"]
    source = SkyCoord(*field["positionDegrees"], unit="deg")
    selected, = json.loads(verify(selected_file, "selected"))["controls"]
    train, holdout = set(selected["trainingGaiaIds"]), set(selected["heldOutGaiaIds"])
    rows = {r["observation"]: r for r in field["detectorMeasurements"] if "failed" not in r}
    first = selected["referenceShortObservation"]
    image, _, wcs, _ = photo["prepare"](control_dir, rows[first])
    stars = select["catalog"](verify(catalog, "catalog"), source, image, wcs)
    del image
    if train != {x[0] for x in stars[::2]} or holdout != {x[0] for x in stars[1::2]}:
        raise ValueError("Prior disjoint Gaia split differs")
    short = [r["observation"] for r in selected["shortFrames"]]
    long = [r["observation"] for r in selected["longFrames"] if any(
        p["radiusArcsec"] == 2.5 and p["eligibleForPhotometricComparison"] for p in r["object"])]
    if (len(short), len(long)) != (3, 5):
        raise ValueError("Selection differs from the frozen source")
    boxes, measures, covariance, omitted = {}, {}, {}, {}
    for name in short+long:
        frame = photo["prepare"](control_dir, rows[name])
        try:
            boxes[name] = stamp(frame, source)
            measures[name] = align["stars_measure"](frame, stars, photo, stellar)
            covariance[name] = recovery["widths"](frame, stars, train, stellar)
        except ValueError as exc:
            omitted[name] = str(exc)
    return source, train, holdout, short, long, boxes, measures, covariance, omitted


def main(control_dir, smp31_dir, selected, wide_gaia, select_code, photo_code, psf_code, mask_code,
         kernel_code, wing_code, align_code, recover_code, output):
    verify(recover_code, "recovery")
    recovery = runpy.run_path(str(recover_code))
    load = recovery["load"]
    load(wing_code, recovery["PINS"]["wings"])
    load(align_code, recovery["PINS"]["alignment"])
    verify(select_code, "selection")
    wings, align, select = (runpy.run_path(str(p)) for p in (wing_code, align_code, select_code))
    align["verify"](psf_code, "stellarPsf")
    for p, key in [(photo_code, "photometry"), (mask_code, "stamp"), (kernel_code, "kernel")]:
        wings["checked"](p, key)
    photo, stellar, mask, kernel = (runpy.run_path(str(p)) for p in (photo_code, psf_code, mask_code, kernel_code))
    manifest = json.loads(verify(control_dir / "riscontro.json", "controlDetectors"))
    source, train, held, short, long, boxes, measures, cov, omitted = controls(
        control_dir, manifest, selected, wide_gaia, select, photo, stellar, align, recovery)
    smp31 = json.loads(wings["checked"](smp31_dir / "riscontro.json", "detectors"))["observations"]
    masks = [(r["observation"], mask["load_long_mask"](smp31_dir, r)) for r in smp31 if r["exposureSeconds"] == 800]
    if len(masks) != 8:
        raise ValueError("Expected eight frozen SMP31 masks")
    variance = max(np.linalg.eigvalsh(value[0])[-1] for value in cov.values()) + .015
    common = {name: wings["broaden"](boxes[name], variance*np.eye(2)-value[0], kernel["kernel"], source)[0]
              for name, value in cov.items()}
    registration, cases, exclusions = [], [], []
    for dst in long:
        if dst not in common:
            continue
        east, north = source.spherical_offsets_to(boxes[dst]["sky"])
        smp31_sky = mask["SOURCE"].spherical_offsets_by(east, north)
        flags = [(name, mask["project_mask"](smp31_sky, packed)) for name, packed in masks]
        for src in short:
            if src not in common:
                continue
            try:
                cal = align["estimate"](measures[src], measures[dst], train, held)
            except ValueError as exc:
                exclusions.append({"long": dst, "short": src, "reason": str(exc)})
                continue
            registration.append({"long":dst, "short":src, "stellarCalibration":cal})
            narrow, wide = [p["scale"] for p in cal["photometry"]]
            dx, dy = cal["shiftEastNorthArcsec"]
            adjusted = boxes[dst]["sky"].spherical_offsets_by(-dx*u.arcsec, -dy*u.arcsec)
            for tag, target, reference in [("native", boxes[dst], boxes[src]), ("commonPSF", common[dst], common[src])]:
                raw, v0 = mask["project_template"](target, reference)
                shift, v1 = mask["project_template"](target | {"sky": adjusted}, reference)
                choices = {"base": (narrow*raw, v0), "shiftedWide": (wide*shift, v1)}
                for mid, flag in flags:
                    cases.append({"target": "LMC-SMP-34", "long":dst, "short":src, "domain":tag, "mask":mid,
                                  "measurements":recovery["measure"](target, choices, flag)})
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"schema":"BKL046_SMP34_TRANSFERRED_SMP31_MASK_RECOVERY_V1",
                   "inputs":PINS | recovery["PINS"] | wings["PINS"] | align["PINS"],
                   "controlLongExposures":long, "templateShortExposures":short,
                   "skyTransfer":"Local spherical east/north offsets about each nebula",
                   "commonFwhmArcsec":float(np.sqrt(8*np.log(2)*variance)),
                   "trainingPsfCounts":{name:value[1] for name,value in cov.items()},
                   "omittedExposures":omitted, "omittedPairs":exclusions, "stellarCalibrations":registration,
                   "trulySaturatedFluxRecovered":False, "scientificClosure":False, "cases":cases}, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))