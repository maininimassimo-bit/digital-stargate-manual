import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys


CAMERA = "BKL046-M51-risposta-EOS6D-20261203"
PROGRAM_PIN = "fd5310881095e52ece2b9c055f74d99ff85c3ba1f303c08a9875344f8b288d56"
REPORT_PIN = "7afcc6dd7188b29474492163672734af3b08446f0931a7b2a561d45761404ff8"
METHODS = ("direct", "bilinear")


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np
    from astropy.io.votable import parse

    lab_dir = args.sources / CAMERA
    program = (lab_dir / "verifica.py").read_bytes()
    report_bytes = (lab_dir / "riscontro.json").read_bytes()
    if sha256(program).hexdigest() != PROGRAM_PIN or sha256(report_bytes).hexdigest() != REPORT_PIN:
        raise ValueError("Frozen EOS 6D analysis differs")
    camera = {"__name__": "frozen_camera"}
    exec(compile(program, str(lab_dir / "verifica.py"), "exec"), camera)
    lab_report = json.loads(report_bytes)
    lab_curve, _ = camera["replay_curve"](np, camera["checked"](lab_dir, camera["CAMERA_PINS"]))
    predecessor = args.sources / camera["BASELINE"]
    baseline = camera["checked"](predecessor, camera["BASELINE_PINS"])
    split = json.loads(baseline["riscontro.json"])
    photometry_module = {"__name__": "frozen_photometry"}
    exec(compile(baseline["verifica.py"], str(predecessor / "verifica.py"), "exec"), photometry_module)
    measured = photometry_module["read_pinned"](args.sources)
    direct, bilinear = (json.loads(measured[key]) for key in METHODS)
    frames = {"direct": [frame["stars"] for frame in direct["frames"]], "bilinear": bilinear["frames"]}
    stars = split["fitIds"] + split["testIds"]
    nfit = len(split["fitIds"])
    ntest = len(split["testIds"])
    if nfit != 29 or ntest != 29 or len(set(stars)) != 58:
        raise ValueError("Frozen fit and test split differ")
    spectra = parse(BytesIO(measured["xp"]), verify="exception").get_first_table().to_table()
    flux = {str(row["source_id"]): row["flux"] for row in spectra}
    wave = np.arange(400, 721, 10)
    flux_arrays = np.asarray([flux[key][:len(wave)] for key in stars], dtype=float)
    blue, red = [np.trapezoid(flux_arrays * np.interp(wave, lab_curve[:, 0], lab_curve[:, k]), wave, axis=1)
                 for k in (3, 1)]
    if (blue <= 0).any() or (red <= 0).any():
        raise ValueError("Nonpositive flux")
    reference = -2.5 * np.log10(blue/red)
    values = np.array([[[frame[key]["blueMinusRedMag"] for key in stars] for frame in frames[method]]
                       for method in METHODS])
    residuals = values - reference
    zeros = np.median(residuals[:, :, :nfit], axis=2)
    errors = abs(residuals[:, None, :, nfit:] - zeros[:, :, None, None])
    p90 = np.quantile(errors, .9, axis=3)
    frozen = lab_report["results"]["irradiance400to720"]["offset"]["methods"]
    for index, method in enumerate(METHODS):
        np.testing.assert_allclose(zeros[index, 0], frozen[method]["fit"]["interceptMag"], atol=1e-14, rtol=0)
        np.testing.assert_allclose(p90[index, 0], frozen[method]["heldOutP90Mag"], atol=1e-14, rtol=0)
    bootstrap = np.random.default_rng(split["bootstrapSeed"]).integers(ntest, size=(split["bootstrapDraws"], ntest))
    p90_delta = p90[1] - p90[0]
    paired_sampling = np.quantile(errors[1][..., bootstrap], .9, axis=-1) - np.quantile(errors[0][..., bootstrap], .9, axis=-1)
    off_diagonal = ~np.eye(3, dtype=bool)
    pooled = []
    for target in range(3):
        available = np.arange(3) != target
        combined_zero = np.median(residuals[:, available, :nfit].reshape(2, -1), axis=1)
        pooled_error = abs(residuals[:, target, nfit:] - combined_zero[:, None])
        pooled_p90 = np.quantile(pooled_error, .9, axis=1)
        paired = np.quantile(pooled_error[1, bootstrap], .9, axis=1) - np.quantile(pooled_error[0, bootstrap], .9, axis=1)
        pooled.append({
            "testFrame": target+1,
            "zeroFitFrames": (np.flatnonzero(available)+1).tolist(),
            "p90MagDirectThenBilinear": pooled_p90.tolist(),
            "bootstrapDifferenceP05P95Mag": np.quantile(paired, [.05, .95]).tolist(),
        })

    report = {
        "schema": "BKL046_M51_XP_COLOR_ZERO_CROSS_FRAME_V1",
        "cameraProgramSha256": PROGRAM_PIN,
        "cameraReportSha256": REPORT_PIN,
        "fitUsesOnlyFrozenCalibrationStars": True,
        "fitUsesUnitSlope": True,
        "fitStars": nfit,
        "testStars": ntest,
        "methodOrder": list(METHODS),
        "matrixOrder": "rows fit frame, columns test frame",
        "fitZeroByMethodAndFrameMag": zeros.tolist(),
        "heldOutP90ByMethodMag": p90.tolist(),
        "bilinearMinusDirectP90Mag": p90_delta.tolist(),
        "bootstrapDifferenceP05P95Mag": np.quantile(paired_sampling, [.05, .95], axis=-1).transpose(1, 2, 0).tolist(),
        "crossFramePairsBilinearLower": int((p90_delta[off_diagonal] < 0).sum()),
        "twoFrameCalibration": pooled,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
