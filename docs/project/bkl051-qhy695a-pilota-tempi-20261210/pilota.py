"""Fit the planned QHY695A exposure times from a measured acquisition pilot."""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import runpy
from statistics import median
import sys

import numpy as np


ROOT = Path(__file__).resolve().parent
ANALYSIS = ROOT.parent / "BKL051-QHY695A-Analisi-Photon-Transfer-20261209"
PLAN_SHA = "44a603b36406f68661aab68737109b2a62cebad40e0cf0ea3abe6a817de1a01e"
ANALYSIS_PINS = {
    "analizza.py": "f75ba26cee2abc7267ead1799a07d5c435bbf983a2d936b06cc895a429da008e",
    "misura.py": "9c733d7af3e436e809606dbaa4edb16c3aa781665fa738bc7fc55ec8b25d4add",
}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def recommend(rows, targets, step, *, linear_tolerance=0.02, plateau_tolerance=0.005):
    """Use a three-point linear reference and an observed high-signal plateau."""
    need(len(rows) >= 6 and math.isfinite(step) and step > 0, "PILOT_EXPOSURE_STEP")
    times = np.asarray([row["exposureSeconds"] for row in rows], dtype=float)
    signals = np.asarray([row["signalAdu"] for row in rows], dtype=float)
    need(np.isfinite(times).all() and np.isfinite(signals).all() and
         times[0] > 0 and np.all(np.diff(times) > 0) and np.all(signals > 0), "PILOT_ORDER_OR_SIGNAL")
    base = median(signals[:3]/times[:3])
    model_error = np.abs(signals/(times*base)-1)
    eligible = (model_error <= linear_tolerance) & np.asarray([not row["endpointSeen"] for row in rows])
    need(eligible[:3].all(), "PILOT_LINEAR_ANCHORS")
    stop = next((index for index, keep in enumerate(eligible) if not keep), len(rows))
    need(stop < len(rows)-1 and np.all(np.diff(signals[:stop]) > 0), "PILOT_NO_BOUNDED_LINEAR_INTERVAL")
    high_a, high_b = signals[-2:]
    need(times[-1] >= 1.10*times[-2] and abs(high_a/high_b-1) <= plateau_tolerance and
         high_b > signals[stop-1], "PILOT_NO_SATURATION_PLATEAU")
    ceiling = float((high_a+high_b)/2)
    targets_adu = ceiling*np.asarray(targets)
    need(targets_adu[0] >= signals[0] and targets_adu[-1] <= signals[stop-1],
         "PILOT_TARGETS_OUTSIDE_LINEAR_BRACKET")
    unrounded = np.interp(targets_adu, signals[:stop], times[:stop])
    chosen = np.rint(unrounded/step)*step
    need(chosen[0] >= times[0] and chosen[-1] <= times[stop-1] and np.all(np.diff(chosen) > 0),
         "PILOT_EXPOSURE_RESOLUTION")
    predicted = np.interp(chosen, times[:stop], signals[:stop])
    return {
        "observedPlateauAdu": ceiling, "lastLinearSignalAdu": float(signals[stop-1]),
        "lastLinearExposureSeconds": float(times[stop-1]), "initialSlopeAduPerSecond": float(base),
        "largestLinearDeviation": float(np.max(model_error[:stop])),
        "exposures": [
            {"targetFraction": fraction, "targetAdu": float(target), "suggestedSeconds": float(seconds),
             "interpolatedFraction": float(adu/ceiling)}
            for fraction, target, seconds, adu in zip(targets, targets_adu, chosen, predicted, strict=True)
        ],
    }


def analyse(directory, manifest_raw, plan_raw, camera_sha):
    need(sha256(plan_raw).hexdigest() == PLAN_SHA, "PILOT_PLAN_PIN")
    for name, pin in ANALYSIS_PINS.items():
        need(sha256((ANALYSIS/name).read_bytes()).hexdigest() == pin, "PILOT_FITS_READER_PIN")
    sys.path.insert(0, str(ANALYSIS))
    reader = runpy.run_path(str(ANALYSIS/"analizza.py"))
    plan, manifest = json.loads(plan_raw), json.loads(manifest_raw)
    need(reader["hex_sha"](camera_sha) and manifest["schema"]=="BKL051_QHY695A_EXPOSURE_PILOT_V1"
         and manifest["planSha256"]==PLAN_SHA, "PILOT_MANIFEST_SCOPE")
    interval = tuple(reader["timestamp"](manifest[key]) for key in ("startUtc","endUtc"))
    need(interval[0] < interval[1], "PILOT_SESSION_INTERVAL")
    records, seen = [], set()
    for level in manifest["levels"]:
        duration = level["exposureSeconds"]
        need(type(duration) in (float,int) and math.isfinite(duration) and duration > 0, "PILOT_EXPOSURE")
        pairs = {}
        for kind in ("FLAT","DARK"):
            entries = level[kind.lower()+"s"]
            need(len(entries)==2 and all(row["exposureSeconds"]==duration for row in entries),
                 "PILOT_MATCHED_PAIRS")
            images = (reader["open_frame"](directory,row,kind,plan["settings"],camera_sha,interval,seen)
                      for row in entries)
            pairs[kind] = reader["pair"](*images)
        result = {"exposureSeconds":duration,"endpointSeen":any(row["endpointSeen"] for row in pairs.values())}
        for region in ("full","centralHalfEachAxis"):
            flat, dark = (pairs[kind]["regions"][region] for kind in ("FLAT","DARK"))
            result[region] = {"signalAdu":flat["meanAdu"]-dark["meanAdu"],
                              "flatDifferenceMeanAdu":flat["differenceMeanAdu"]}
        records.append(result)
    proposed = {
        name: recommend([{"exposureSeconds":row["exposureSeconds"],"endpointSeen":row["endpointSeen"],**row[name]}
                         for row in records],plan["targetFractionsOfMeasuredNetSaturation"],
                        manifest["exposureStepSeconds"])
        for name in ("full","centralHalfEachAxis")
    }
    return {"schema":"BKL051_QHY695A_PILOT_TIMES_V1","planSha256":PLAN_SHA,"verifiedFITS":len(seen),
            "manifestSha256":sha256(manifest_raw).hexdigest(),"proposals":proposed,"pilotMeasurements":records,
            "linearToleranceProvisional":0.02,"plateauToleranceProvisional":0.005,
            "scientificClosure":False,"nativeExecutions":0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("directory","manifest","plan","output"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--camera-id-sha256",required=True)
    args = parser.parse_args()
    result = analyse(args.directory,args.manifest.read_bytes(),args.plan.read_bytes(),args.camera_id_sha256)
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(result, indent=2, sort_keys=True, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
