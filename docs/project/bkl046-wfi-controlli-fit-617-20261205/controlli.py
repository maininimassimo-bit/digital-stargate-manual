import hashlib
import importlib.util
import itertools
import json
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits


PLATES = ("riscontro-tracce-lmc7b.json", "riscontro-tracce-lmc4b.json",
          "riscontro-angolo-lmc4-prima.json", "riscontro-angolo-lmc4-seconda.json")


def checked(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Digest different: {path.name}")
    return data


def fit_module(path, expected):
    code = checked(path, expected)
    spec = importlib.util.spec_from_file_location("fixed_wfi_fit", path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(code, str(path), "exec"), module.__dict__)
    return module


def pose_stamps(fit, source, pose, geometric, neighbours, plate, sky, plan):
    file = source / (pose["id"].replace(":", "-") + ".fits")
    with file.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != geometric["expandedSha256"]:
            raise ValueError("Bad FITS digest")
    affine = np.array(plate["tangentAffine"])
    centres = sky @ np.linalg.inv(affine) + pose["xyZeroOrigin"]
    hx, hy = plan["stampHalfSize"]
    offsets = [(0, 0)] + [row["detectorOffsetXYPix"] for row in neighbours["knownHstNeighbours"]]
    rc = np.rint(centres).astype(int)
    for (x1, y1), (x2, y2) in itertools.combinations(rc, 2):
        if abs(x1-x2) <= 2*hx and abs(y1-y2) <= 2*hy:
            raise ValueError("Overlap between translated stamps")
    stamps = []
    with fits.open(file, memmap=True, do_not_scale_image_data=True) as images:
        hdu = images[pose["chip"]]
        for (x0, y0), (xx, yy) in zip(centres, rc):
            data = hdu.data[yy-hy:yy+hy+1, xx-hx:xx+hx+1].astype(float)
            if data.shape != (2*hy+1, 2*hx+1):
                raise ValueError("Clipped control stamp")
            data = data * hdu.header.get("BSCALE", 1) + hdu.header.get("BZERO", 0)
            x, y = np.meshgrid(np.arange(xx-hx,xx+hx+1)-x0, np.arange(yy-hy,yy+hy+1)-y0)
            good = np.isfinite(data) & (data < plan["saturationAdU"])
            outer = good & ((abs(x)>16) | (abs(y)>12))
            bg = fit.background(x[outer], y[outer], 2)
            residual = data[outer] - bg @ np.linalg.lstsq(bg, data[outer], rcond=None)[0]
            sigma = 1.4826 * np.median(abs(residual - np.median(residual)))
            if not np.isfinite(sigma) or sigma <= 0:
                raise ValueError("Bad control scatter")
            stamps.append((x[good], y[good], data[good], offsets, sigma, int(data.size-good.sum())))
    return stamps


def main():
    source, crowd_path, joint, plan_path, output = map(Path, sys.argv[1:])
    plan_bytes = plan_path.read_bytes()
    plan = json.loads(plan_bytes)
    fit = fit_module(joint/"fit.py", plan["fitCodeSha256"])
    old = json.loads(checked(joint/"riscontro.json", plan["fitResultSha256"]))
    model = json.loads(checked(joint/"piano.json", plan["fitPlanSha256"]))
    assert old["planSha256"] == plan["fitPlanSha256"]
    trace = json.loads(checked(source/"riscontro-traccia-locale.json", model["traceSha256"]))
    geometry = json.loads(checked(source/"riscontro-geometria-wfi.json", model["geometrySha256"]))
    crowd = json.loads(checked(crowd_path, model["crowdingSha256"]))
    geometric = {r["id"]:r for r in geometry["frames"]}
    neighbours = {r["id"]:r for r in crowd["frames"]}
    points = [(0,0)] + [p for p in itertools.product(plan["skyGridIntegerOffsets"], repeat=2) if p != (0,0)]
    sky = np.array(points)*plan["gridStepArcsec"]
    by_pose = []
    for path, pose in zip(PLATES,trace["poses"],strict=True):
        plate = json.loads(checked(source/path, pose["plateSha256"]))
        assert plate["archiveId"] == pose["id"] and pose["plateSha256"] == neighbours[pose["id"]]["plateSha256"]
        by_pose.append(pose_stamps(fit,source,pose,geometric[pose["id"]],neighbours[pose["id"]],
                                  plate["registration"],sky,model))
    cases = []
    for base in old["cases"]:
        measured = [fit.scenario(stamps,model["dispersionFwhm"],base["crossFwhm"],base["dispersionShift"],
                                 base["backgroundDegree"]) for stamps in zip(*by_pose,strict=True)]
        if measured[0] != base:
            raise ValueError("Exact science-position replay failed")
        target = measured[0]["commonAmplitudeADU"]
        controls = [r["commonAmplitudeADU"] for r in measured[1:]]
        count = len(controls)
        thresholds = [max(0,*controls[:i],*controls[i+1:]) for i in range(count)]
        levels = [{"levelADU":level,
                   "controlExceedances":sum(a+level>th for a,th in zip(controls,thresholds)),
                   "targetExceedsAllControlsAndZero":target+level>max(0,*controls)}
                  for level in plan["injectedAdU"]]
        cases.append({"crossFwhm":base["crossFwhm"],"dispersionShift":base["dispersionShift"],
                      "backgroundDegree":base["backgroundDegree"],"targetADU":target,"controlsADU":controls,
                      "targetLowerRankNumerator":1+sum(a<=target for a in controls),
                      "targetUpperRankNumerator":1+sum(a>=target for a in controls),
                      "rankDenominator":1+count,"positiveControls":sum(a>0 for a in controls),
                      "analyticalInjections":levels})
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"planSha256":hashlib.sha256(plan_bytes).hexdigest(),"poseOrder":old["poseOrder"],
                   "controlEastNorthArcsec":sky[1:].tolist(),"targetFitsExactlyReplayed":len(cases),
                   "overlapWithinPose":False,"cases":cases,"independentSpectrumQualified":False,
                   "statisticalDetectionLimitQualified":False},f,indent=2,allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main()
