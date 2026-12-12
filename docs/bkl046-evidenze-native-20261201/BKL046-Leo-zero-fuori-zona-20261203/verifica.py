import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys


INPUTS = {
    "transfer": ("BKL046-Leo-GaiaXP-disponibilita-20261203/riscontro.json", "4df7ac0d47685a1291b20fdc1190de148da61079bebb96252ed2109ab3922876"),
    "bpRp": ("BKL046-Leo-GaiaXP-disponibilita-20261203/bp-rp.vot", "6af52da0844852cfc09d49e1f4eb3d7c5246ebc7df2536e6c18e43871672b235"),
    "rawColors": ("BKL046-Leo-trasferimento-cromatico-20261203/riscontro.json", "a53aa444bc56b0ca8e843e9edf0642d38cf73c0d7f0e33bf2d453002d5340738"),
    "plate": ("BKL046-Leo-Gaia-20261203/riscontro.json", "91015d01fe823bce12ecbbbf678248abec44eef0394e547625197e8a6f3db195"),
}
METHODS = ("direct", "bilinear")
MODELS = ("fixedM51", "leoZeroOnly", "leoSlopeAndZero")


def load(root):
    results = {}
    for key, (name, pin) in INPUTS.items():
        raw = (root / name).read_bytes()
        if sha256(raw).hexdigest() != pin:
            raise ValueError(f"Frozen source differs: {name}")
        results[key] = raw if key == "bpRp" else json.loads(raw)
    return results


def evaluate(np, ref, observed, zone, prior):
    fixed_slope, fixed_zero = prior["slope"], prior["zeroMag"]
    residuals = np.empty((len(MODELS), *observed.shape))
    residuals[0] = observed-(fixed_zero+fixed_slope*ref)
    params, region_results = [], []
    for group in range(4):
        test = zone == group
        fit = ~test
        fixed_delta = residuals[0, 0, fit]
        zero_only = fixed_zero+np.median(fixed_delta)
        fit_matrix = np.column_stack((ref[fit], np.ones(fit.sum())))
        (slope, _), _, rank, _ = np.linalg.lstsq(fit_matrix, observed[0, fit], rcond=None)
        if rank != 2:
            raise ValueError("Degenerate split calibration")
        zero = np.median(observed[0, fit]-slope*ref[fit])
        residuals[1][:, test] = observed[:, test]-(zero_only+fixed_slope*ref[test])
        residuals[2][:, test] = observed[:, test]-(zero+slope*ref[test])
        params.append({"withheldQuadrant": group, "fitStars": int(fit.sum()), "testStars": int(test.sum()),
                       "leoZeroOnlyShiftMag": float(zero_only-fixed_zero),
                       "leoLocalSlope": float(slope), "leoLocalZeroMag": float(zero)})
        region_results.append({
            "withheldQuadrant": group,
            "testP90MagByModelThenPose": np.quantile(abs(residuals[:, :, test]), .9, axis=2).tolist(),
            "testMedianBiasMagByModelThenPose": np.median(residuals[:, :, test], axis=2).tolist(),
        })
    p90 = np.quantile(abs(residuals), .9, axis=2)
    bias = np.median(residuals, axis=2)
    np.testing.assert_allclose(p90[0], prior["LeoAll"]["heldOutP90Mag"], atol=1e-14, rtol=0)
    np.testing.assert_allclose(bias[0], prior["LeoAll"]["heldOutMedianBiasMag"], atol=1e-14, rtol=0)
    return {"fitCoefficientsByExcludedRegion": params, "resultsByRegion": region_results,
            "testP90MagByModelThenPose": p90.tolist(), "testMedianBiasMagByModelThenPose": bias.tolist()}


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np
    from astropy.io.votable import parse

    data = load(args.sources)
    table = parse(BytesIO(data["bpRp"]), verify="exception").get_first_table().to_table()
    bp_rp = {str(r["SOURCE_ID"]): float(r["bp_rp"]) for r in table
             if not np.ma.is_masked(r["bp_rp"]) and np.isfinite(r["bp_rp"])}
    frames = data["rawColors"]["reportFrames"]
    keys = sorted([key for key in data["plate"]["heldOutIdsCommonToThreeFrames"] if key in bp_rp and all(
        frame[key][method]["status"] == "MEASURED" for frame in frames for method in METHODS)], key=int)
    if len(keys) != 50:
        raise ValueError("Unexpected frozen broadband cohort")
    centroids = data["plate"]["frames"][0]["gaiaCentroidsNativeXY"]["test"]
    coords = np.array([centroids[key] for key in keys])
    division = np.median(coords, axis=0)
    zones = (coords[:, 0] >= division[0]).astype(int) + 2*(coords[:, 1] >= division[1]).astype(int)
    counts = np.bincount(zones, minlength=4)
    if (counts < 8).any():
        raise ValueError("Too few validation stars per quadrant")
    colors = {method: np.array([[frame[key][method]["blueMinusRedMag"] for key in keys] for frame in frames])
              for method in METHODS}
    pred = np.array([bp_rp[key] for key in keys])
    report = {
        "schema": "BKL046_LEO_SPATIAL_HOLDOUT_BROADBAND_CALIBRATION_V1",
        "inputs": INPUTS,
        "quadrantSplitNativeXY": division.tolist(),
        "quadrantCounts": counts.tolist(),
        "quadrantsFromPositionsOnly": True,
        "calibrationUsesOnlyFirstLeoFrameAndOtherQuadrants": True,
        "predictionOrder": list(MODELS),
        "methods": {method: evaluate(np, pred, colors[method], zones, data["transfer"]["fitsM51FirstFrameOnly"][method])
                    for method in METHODS},
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
