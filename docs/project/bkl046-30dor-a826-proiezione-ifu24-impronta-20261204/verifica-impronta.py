"""Measure field-wide directional support without target-region or raw-flag fitting."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

root, work, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

nominal_code = "40a79c6de82bf7dbffe6a7cdb47501466e20ec2256eb263b85a0f7ba94072555"
nominal_report = "0fee8aa9f97cdaf53d13e28d86b5679d877fa2c7659fc271166e3d1a5077cfa8"
prior = root / "BKL046-30Dor-A826-proiezione-IFU24-20261204"
angular_grid = np.deg2rad(np.arange(16)*11.25)
unit_vectors = np.column_stack((np.cos(angular_grid), np.sin(angular_grid)))
train = np.arange(16)%2 == 0

def digest(data):
    return sha256(data).hexdigest()

def validate(path, expected):
    value = path.read_bytes()
    if digest(value) != expected:
        raise ValueError(f"Different content: {path.name}")
    return value

def bounds(points):
    projection = points @ unit_vectors.T
    return np.array([projection.min(axis=0), projection.max(axis=0)])

def fit(model, measured):
    direction_shift = np.mean(measured-model, axis=0)
    shift = np.linalg.lstsq(unit_vectors[train], direction_shift[train], rcond=None)[0]
    residual = measured-model-(unit_vectors @ shift)
    return (shift, float(np.max(np.abs(residual[:,~train]))),
            float(np.sqrt(np.mean(residual[:,~train]**2))))

def check_exposure(ns):
    image_path = ns["thin"]
    h = ns["h"]
    out_wcs = WCS(h).celestial
    exposure_wcs = ns["w"]
    reference_wcs = ns["reference_wcs"]
    target = np.column_stack((ns["target_x"],ns["target_y"]))
    geom = ns["geom"]
    center = ns["coordinates"]
    # Model each slice with both endpoints and nominal half-spaxel across-slice extent.
    angle = np.deg2rad(geom["angle"])
    normal = np.column_stack((-np.sin(angle),np.cos(angle)))
    footprint = np.concatenate([
        center(geom, direction * geom["width"]/2) + cross*.5*normal
        for direction in (-1,1) for cross in (-1,1)])
    wave = ns["grid"]
    nearest = np.argmin(abs(wave-6568.74))
    planes = []
    with fits.open(image_path, memmap=True) as hdus:
        for i in [nearest-1,nearest,nearest+1]:
            wl = wave[i]
            valid = np.isfinite(hdus["DATA"].data[i]) & (hdus["STAT"].data[i] > 0) & np.isfinite(hdus["STAT"].data[i])
            y, x = np.where(valid)
            observed = np.column_stack(reference_wcs.world_to_pixel(out_wcs.pixel_to_world(x,y)))
            dr_arcsec = np.rad2deg(np.tan(np.arccos(1/ns["airmass"])) * (
                ns["refraction"](7000.,ns["temperature"],ns["vapor"],ns["pressure"]) -
                ns["refraction"](wl,ns["temperature"],ns["vapor"],ns["pressure"]))) * 3600.
            focal = footprint + dr_arcsec*ns["dar_dir"]/.2
            predicted = np.column_stack(reference_wcs.world_to_pixel(exposure_wcs.pixel_to_world(*(focal-1).T)))
            if len(observed) < 80000 or not np.all(np.isfinite(observed)) or not np.all(np.isfinite(predicted)):
                raise ValueError("Measured footprint unexpectedly incomplete")
            model, observed_bounds = bounds(predicted), bounds(observed)
            shift, maximum, rms = fit(model, observed_bounds)
            synthetic = np.array([2.57,-1.31])
            control, control_max, _ = fit(model,bounds(observed+synthetic))
            if not np.allclose(control-shift,synthetic,atol=1e-10) or abs(control_max-maximum)>1e-10:
                raise ValueError("Known shift control failed")
            opposite_max = float(np.max(np.abs((observed_bounds-model+(unit_vectors@shift))[:,~train])))
            measured_mid = observed_bounds.mean(axis=0)
            model_mid = model.mean(axis=0)
            held_mid_no_shift = np.linalg.norm((measured_mid-model_mid)[~train])
            held_mid_fit = np.linalg.norm((measured_mid-model_mid-unit_vectors@shift)[~train])
            planes.append(dict(wavelengthAngstrom=float(wl),finiteWithPositiveVariance=len(observed),
                               shiftPixels=shift.tolist(),heldEdgeMaxPixels=maximum,heldEdgeRmsPixels=rms,
                               heldOppositeShiftEdgeMaxPixels=opposite_max,
                               heldDirectionalMidpointL2BeforePixels=float(held_mid_no_shift),
                               heldDirectionalMidpointL2AfterPixels=float(held_mid_fit)))
    projected = ns["projected"]
    corrected_wave = ns["bary_wave"]
    tests = {}
    for half in (.625,6.):
        chosen = abs(corrected_wave-6568.74) <= half
        deltas = projected[chosen,None,:]+np.asarray(planes[1]["shiftPixels"])-target[None,:,:]
        nearest_fit = float(np.min(np.linalg.norm(deltas,axis=-1)))
        trials = {}
        for margin in (1.,2.,4.):
            # Stress translations by allowing independent displacements on both axes.
            remaining = np.maximum(np.abs(deltas)-margin,0.)
            trials[str(margin)] = float(np.min(np.linalg.norm(remaining,axis=-1))*.2)
        tests[str(half)] = dict(nearestAfterFitArcsec=nearest_fit*.2,
                               minUnderAdditionalBoxShiftArcsec=trials)
    results.append(dict(raw=ns["label"],singleCube=ns["entry"]["id"],planes=planes,flagTests=tests))

source = validate(prior/"verifica-proiezione.py",nominal_code).decode("utf-8").replace("\r\n","\n")
for old, new in (
    ("root, work, runtime, output = map(Path, sys.argv[1:])","root, work, runtime, output = paths"),
    ("    rows.append(dict(raw=label","    check_exposure(globals())\n    rows.append(dict(raw=label")):
    if source.count(old)!=1:
        raise ValueError("Nominal code hook changed")
    source = source.replace(old,new)
results = []
with tempfile.TemporaryDirectory() as temporary:
    intermediate = Path(temporary)/"nominal.json"
    context = dict(paths=(root,prior,runtime,intermediate),check_exposure=check_exposure)
    exec(compile(source,str(prior/"verifica-proiezione.py"),"exec"),context)
    validate(intermediate,nominal_report)
report = dict(schema="BKL046_30DOR_IFU24_DIRECTIONAL_FOOTPRINT_V1",nominalCodeSha256=nominal_code,
              nominalReportSha256=nominal_report,trainingAnglesDegrees=np.rad2deg(angular_grid[train]).round(6).tolist(),
              heldAnglesDegrees=np.rad2deg(angular_grid[~train]).round(6).tolist(),
              knownTranslationControlPassed=True,modelWeightsAvailable=False,
              footprintResidualIsAstrometricConfidenceBound=False,causationEstablished=False,rows=results)
with output.open("x", encoding="utf-8",newline="\n") as f:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=f)
