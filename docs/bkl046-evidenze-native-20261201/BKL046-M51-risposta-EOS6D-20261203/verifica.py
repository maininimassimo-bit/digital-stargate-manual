import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys


CAMERA_PINS = {
    "info.txt": "7782687a6f7c93cbbff8dc840340fc9845fdfeb54636a77b8864a728f252618c",
    "response.dat": "8326c41a3b57a7444d075bdb823deec945dbca45e70ad128dc0546513e855410",
    "camera.dat": "7a98fc313ff52a9373d1debbb158699cd8ad90b5133e670146c1bed5f52670cb",
    "diode.dat": "d6d969f5784403b45d7f407167497496b9086cad9d391b101185f439527b979c",
    "TSL235_2020.dat": "499b88e536248ec72083eac51d4f185d6da91ba15edcb58979497c9e4761a8d9",
    "process_data.c": "54c593e4e4d7a79909dd8e8e764be6c1a5c9c2c55e970d686c70469689c49d9b",
    "source-readme.md": "63638f7d658406f5486c76a4c0211743a5a156b75904741373128ddb6f315e7b",
}
BASELINE = "BKL046-M51-colore-GaiaXP-20261203"
BASELINE_PINS = {
    "verifica.py": "53c6257b91206e787a18f02c767c14d31470dc40d252e7c6a00500824b209dec",
    "riscontro.json": "21b425374b071bb126738ceb2bf9401820431274e1660c59c1c3ce64c15aa9f1",
}


def checked(directory, pins):
    results = {}
    for name, pin in pins.items():
        raw = (directory / name).read_bytes()
        if sha256(raw).hexdigest() != pin:
            raise ValueError(f"Input differs: {name}")
        results[name] = raw
    return results


def replay_curve(np, measurements):
    curve = np.loadtxt(BytesIO(measurements["response.dat"]))
    camera = np.loadtxt(BytesIO(measurements["camera.dat"]))
    diode = np.loadtxt(BytesIO(measurements["diode.dat"]))
    diode_ref = np.loadtxt(BytesIO(measurements["TSL235_2020.dat"]), delimiter=",")
    _, _, _, _, start, step = measurements["info.txt"].decode("ascii").splitlines()
    wave = (int(start) + int(step)*np.arange(len(curve))) / 10
    np.testing.assert_array_equal(curve[:, 0], wave)
    if len(camera) != len(diode) or len(camera) != 2*len(wave):
        raise ValueError("Unexpected light/dark pairing")
    dark = diode[::2].copy()
    dark[:-1] = (dark[:-1] + dark[1:]) / 2
    diode_net = diode[1::2] - dark
    if (diode_net <= 0).any() or not (np.diff(diode_ref[:, 0]) > 0).all():
        raise ValueError("Invalid photodiode record")
    source_response = np.interp(wave, diode_ref[:, 0], diode_ref[:, 1])
    camera_net = np.maximum(0, camera[1::2] - camera[::2])
    replay = camera_net * (source_response/diode_net)[:, None]
    np.testing.assert_allclose(replay, curve[:, 1:], atol=5.01e-7, rtol=0)
    return curve, float(abs(replay - curve[:, 1:]).max())


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np
    from astropy.io.votable import parse

    lab_source = checked(Path(__file__).parent, CAMERA_PINS)
    curve, replay_error = replay_curve(np, lab_source)
    baseline = checked(args.sources / BASELINE, BASELINE_PINS)
    frozen_report = json.loads(baseline["riscontro.json"])
    module = {"__name__": "frozen_m51_color_reference"}
    exec(compile(baseline["verifica.py"], BASELINE + "/verifica.py", "exec"), module)
    photometry = module["read_pinned"](args.sources)
    direct, bilinear = (json.loads(photometry[key]) for key in ("direct", "bilinear"))
    stars = frozen_report["fitIds"] + frozen_report["testIds"]
    train = np.arange(len(stars)) < len(frozen_report["fitIds"])
    table = parse(BytesIO(photometry["xp"]), verify="exception").get_first_table().to_table()
    by_id = {str(row["source_id"]): row["flux"] for row in table}
    spectra = np.asarray([by_id[key] for key in stars], dtype=float)
    wave = np.arange(400, 801, 10)
    frames = {"direct": [frame["stars"] for frame in direct["frames"]], "bilinear": bilinear["frames"]}
    observed = {method: np.array([[f[key]["blueMinusRedMag"] for key in stars] for f in series])
                for method, series in frames.items()}
    if not np.isfinite(spectra).all() or not all(np.isfinite(arr).all() for arr in observed.values()):
        raise ValueError("Nonfinite photometry or spectra")
    draws = np.random.default_rng(frozen_report["bootstrapSeed"]).integers(
        int((~train).sum()), size=(frozen_report["bootstrapDraws"], int((~train).sum())))

    results = {}
    for name, lo, hi, photon_weight in (("irradiance400to720", 400, 720, False),
                                        ("irradiance410to690", 410, 690, False),
                                        ("lambdaWeightStress400to720", 400, 720, True)):
        support = (wave >= lo) & (wave <= hi)
        grid = wave[support]
        flux = spectra[:, support]
        weights = grid if photon_weight else 1.
        integrals = [np.trapezoid(flux * weights * np.interp(grid, curve[:, 0], curve[:, channel]), grid, axis=1)
                     for channel in (3, 1)]
        if (np.asarray(integrals) <= 0).any():
            raise ValueError(f"Nonpositive modeled flux: {name}")
        ref = -2.5 * np.log10(integrals[0] / integrals[1])
        entry = {}
        for fit_kind in ("offset", "linear"):
            fits = {method: module["evaluate"](np, ref, pixels, train, fit_kind)
                    for method, pixels in observed.items()}
            first, second = [abs(fits[key][1]) for key in ("direct", "bilinear")]
            difference = np.quantile(second[:, draws], .9, axis=2) - np.quantile(first[:, draws], .9, axis=2)
            entry[fit_kind] = {
                "methods": {method: {"fit": coefficients,
                                     "heldOutP90Mag": np.quantile(abs(errors), .9, axis=1).tolist(),
                                     "heldOutBiasMag": np.median(errors, axis=1).tolist(),
                                     "priorBoxHeldOutP90Mag": frozen_report["comparisonsByShiftNm"]["0"][fit_kind]["methods"][method]["heldOutP90Mag"]}
                            for method, (coefficients, errors) in fits.items()},
                "pairedBootstrapP05P95BilinearMinusDirectP90Mag": np.quantile(difference, [.05, .95], axis=1).T.tolist(),
            }
        results[name] = entry
    report = {
        "schema": "BKL046_M51_EOS6D_LAB_RESPONSE_TRANSFER_V1",
        "sourceCommit": "b61a2870588244c4a99bb0b74f392d1837d0adf5",
        "cameraInputs": CAMERA_PINS,
        "baselinePins": BASELINE_PINS,
        "replayedPublishedCurveMaximumRoundingError": replay_error,
        "fitStars": int(train.sum()),
        "testStars": int((~train).sum()),
        "labSetupDiffersFromExposureSetup": True,
        "results": results,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
