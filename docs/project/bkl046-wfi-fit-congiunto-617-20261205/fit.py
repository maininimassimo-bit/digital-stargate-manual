import hashlib
import itertools
import json
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits


def checked_json(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Bad input digest: {path.name}")
    return json.loads(raw)


def background(x, y, degree):
    x, y = x / 24, y / 15
    columns = [np.ones_like(x), x, y]
    if degree == 2:
        columns.extend((x * x, x * y, y * y))
    return np.column_stack(columns)


def gaussian(x, y, dx, dy, wx, wy):
    model = np.exp(-4 * np.log(2) * (((x - dx) / wx)**2 + ((y - dy) / wy)**2))
    return model / model.sum()


def load_pose(source, geom, pose, crowd, plan):
    if pose["plateSha256"] != crowd["plateSha256"]:
        raise ValueError("Mismatched plates")
    path = source / (pose["id"].replace(":", "-") + ".fits")
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != geom["expandedSha256"]:
            raise ValueError(f"Bad input digest: {path.name}")
    x0, y0 = pose["xyZeroOrigin"]
    xx, yy = map(round, (x0, y0))
    hx, hy = plan["stampHalfSize"]
    with fits.open(path, memmap=True, do_not_scale_image_data=True) as images:
        hdu = images[pose["chip"]]
        raw = hdu.data[yy-hy:yy+hy+1, xx-hx:xx+hx+1].astype(float)
        stamp = raw * hdu.header.get("BSCALE", 1) + hdu.header.get("BZERO", 0)
    if stamp.shape != (2*hy+1, 2*hx+1):
        raise ValueError("Stamp clipped by detector")
    x, y = np.meshgrid(np.arange(xx-hx, xx+hx+1)-x0, np.arange(yy-hy, yy+hy+1)-y0)
    good = np.isfinite(stamp) & (stamp < plan["saturationAdU"])
    x, y, data = x[good], y[good], stamp[good]
    offsets = [(0, 0)] + [row["detectorOffsetXYPix"] for row in crowd["knownHstNeighbours"]]
    if len(offsets) != 4:
        raise ValueError("Expected three local companions")
    outer = (abs(x) > 16) | (abs(y) > 12)
    residual = data[outer] - (base := background(x[outer], y[outer], 2)) @ np.linalg.lstsq(base, data[outer], rcond=None)[0]
    sigma = 1.4826 * np.median(abs(residual - np.median(residual)))
    if not np.isfinite(sigma) or sigma <= 0:
        raise ValueError("Unusable outer scatter")
    return x, y, data, offsets, sigma, int(stamp.size - good.sum())


def project(matrix, vectors):
    return vectors - matrix @ np.linalg.lstsq(matrix, vectors, rcond=None)[0]


def round_value(v):
    return round(float(v), 7)


def estimate(rpairs, indices):
    numerator = sum(rpairs[i][0] @ rpairs[i][1] for i in indices)
    information = sum(rpairs[i][0] @ rpairs[i][0] for i in indices)
    return round_value(numerator / information)


def scenario(poses, wx, wy, shift, degree):
    rows, pairs = [], []
    for x, y, data, offsets, sigma, masked in poses:
        bg = background(x, y, degree)
        templates = np.column_stack([gaussian(x,y,dx+shift,dy,wx,wy) for dx,dy in offsets])
        target, neighbours = templates[:, 0], templates[:, 1:]
        unsubtracted = project(bg, target)
        transformed = project(np.column_stack((bg, neighbours)), np.column_stack((target, data))) / sigma
        col, obs = transformed.T
        pairs.append((col, obs))
        vif = (unsubtracted @ unsubtracted) / (col @ col * sigma**2)
        rows.append({
            "maskedPixels": masked,
            "outerScatterADU": round_value(sigma),
            "withoutNeighboursADU": round_value(unsubtracted @ data / (unsubtracted @ unsubtracted)),
            "withNeighboursADU": round_value(col @ obs / (col @ col)),
            "varianceInflationGeometryOnly": round_value(vif),
        })
    indices = range(len(pairs))
    return {"crossFwhm": wy, "dispersionShift": shift, "backgroundDegree": degree, "poses": rows,
            "commonAmplitudeADU": estimate(pairs, indices),
            "leaveOnePoseOutADU": [estimate(pairs, [i for i in indices if i != j]) for j in indices]}


def main():
    source, crowd_path, plan_path, output = map(Path, sys.argv[1:])
    plan_bytes = plan_path.read_bytes()
    plan = json.loads(plan_bytes)
    geometry = checked_json(source / "riscontro-geometria-wfi.json", plan["geometrySha256"])
    trace = checked_json(source / "riscontro-traccia-locale.json", plan["traceSha256"])
    crowd = checked_json(crowd_path, plan["crowdingSha256"])
    geom = {row["id"]: row for row in geometry["frames"]}
    offsets = {row["id"]: row for row in crowd["frames"]}
    ids = [row["id"] for row in trace["poses"]]
    if len(set(ids)) != 4 or set(ids) != set(geom) or set(ids) != set(offsets):
        raise ValueError("Four matching unique WFI poses required")
    inputs = [load_pose(source, geom[p["id"]], p, offsets[p["id"]], plan) for p in trace["poses"]]
    cases = [scenario(inputs, plan["dispersionFwhm"], *case) for case in itertools.product(
        plan["crossFwhm"], plan["dispersionShift"], plan["backgroundDegree"])]
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"planSha256": hashlib.sha256(plan_bytes).hexdigest(), "poseOrder": ids,
                   "inputs": [{k: geom[i][k] for k in ("id", "expandedBytes", "expandedSha256")} for i in ids],
                   "cases": cases, "physicalFluxCalibrated": False, "lineIdentified": False,
                   "independentSpectrumQualified": False}, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main()
