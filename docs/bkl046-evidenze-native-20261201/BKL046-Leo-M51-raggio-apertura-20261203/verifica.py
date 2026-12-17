import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


FILES = {
    "leoCode": ("BKL046-Leo-trasferimento-cromatico-20261203/verifica.py", "3984e0657268c4f12a2a60223f1ebbee4e8f79000fd407c2c515aef6b807503f"),
    "leoReport": ("BKL046-Leo-trasferimento-cromatico-20261203/riscontro.json", "a53aa444bc56b0ca8e843e9edf0642d38cf73c0d7f0e33bf2d453002d5340738"),
    "m51Code": ("BKL046-M51-bilineare-20261203/verifica.py", "a5228a3ed1cf6e1c27020b6f45764b650ed1abec064e744038e0c2494d9f2fed"),
    "m51Report": ("BKL046-M51-bilineare-20261203/riscontro.json", "cf29fae3c795d6b13680db3cbb9245e0d11ca8d3080a46f220765a7ab7be72b5"),
    "m51Split": ("BKL046-M51-colore-GaiaXP-20261203/riscontro.json", "21b425374b071bb126738ceb2bf9401820431274e1660c59c1c3ce64c15aa9f1"),
    "bpRp": ("BKL046-Leo-GaiaXP-disponibilita-20261203/bp-rp.vot", "6af52da0844852cfc09d49e1f4eb3d7c5246ebc7df2536e6c18e43871672b235"),
}
RADII = (4, 6, 8)


def instruments(scope, retained):
    original = scope["measure"]
    control = scope["verify_interpolation"]
    in_control = False

    def safe_control(np):
        nonlocal in_control
        in_control = True
        try:
            control(np)
        finally:
            in_control = False

    def measure(np, image, center, limits, aperture, annulus):
        result = original(np, image, center, limits, aperture, annulus)
        if not in_control:
            if aperture != 6 or tuple(annulus) != (9, 13):
                raise ValueError("Frozen PSD aperture differs")
            retained.append({str(radius): result if radius == 6 else
                             original(np, image, center, limits, radius, annulus) for radius in RADII})
        return result

    scope["measure"] = measure
    scope["verify_interpolation"] = safe_control


def replay(args, files, field):
    directory = args.sources / FILES[field + "Code"][0]
    scoped = {"__name__": "frozen_" + field, "__file__": str(directory)}
    exec(compile(files[field+"Code"], str(directory), "exec"), scoped)
    retained = []
    if field == "m51":
        instruments(scoped, retained)
    else:
        original_imported = scoped["imported"]

        def capture(path, key):
            scope = original_imported(path, key)
            if key == "bilinearProgram":
                instruments(scope, retained)
            return scope

        scoped["imported"] = capture

    with TemporaryDirectory(prefix="bkl046-aperture-replay-") as work:
        output = Path(work) / "replay.json"
        previous = sys.argv
        try:
            sys.argv = ["verifica.py", "--sources", str(args.sources), "--packages", str(args.packages),
                        "--vc", str(args.vc), "--output", str(output)]
            scoped["main"]()
        finally:
            sys.argv = previous
        if output.read_bytes() != files[field+"Report"]:
            raise ValueError(f"{field} aperture-6 report did not replay")

    baseline = json.loads(files[field+"Report"])
    frames = baseline["frames"] if field == "m51" else baseline["reportFrames"]
    items = iter(retained)
    captured = []
    for frame in frames:
        result = {}
        for key, row in frame.items():
            native = row if field == "m51" else row["bilinear"]
            if native["status"] == "DIRECT_FILTER_EXCLUDED":
                continue
            apertures = next(items)
            if apertures["6"] != native:
                raise ValueError("Replayed aperture order differs")
            result[key] = apertures
        captured.append(result)
    if next(items, None) is not None:
        raise ValueError("Unexpected extra apertures")
    return captured


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "vc", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np
    from astropy.io.votable import parse

    files = {}
    for key, (name, pin) in FILES.items():
        files[key] = (args.sources / name).read_bytes()
        if sha256(files[key]).hexdigest() != pin:
            raise ValueError(f"Frozen source differs: {name}")
    m51, leo = (replay(args, files, field) for field in ("m51", "leo"))
    table = parse(BytesIO(files["bpRp"]), verify="exception").get_first_table().to_table()
    ref = {str(r["SOURCE_ID"]): float(r["bp_rp"]) for r in table
           if not np.ma.is_masked(r["bp_rp"]) and np.isfinite(r["bp_rp"])}

    def eligible(series):
        common = set.intersection(*(set(frame) for frame in series))
        return {key for key in common if key in ref and all(
            frame[key][str(radius)]["status"] == "MEASURED" for frame in series for radius in RADII)}

    m51_set = eligible(m51)
    leo_ids = sorted(eligible(leo), key=int)
    split = json.loads(files["m51Split"])
    fit_ids = [key for key in split["fitIds"] if key in m51_set]
    test_ids = [key for key in split["testIds"] if key in m51_set]
    if min(len(fit_ids), len(test_ids), len(leo_ids)) < 15:
        raise ValueError("Insufficient common aperture cohort")
    xfit = np.array([ref[key] for key in fit_ids])
    results = {}
    for radius in RADII:
        key = str(radius)
        fit = np.array([m51[0][star][key]["blueMinusRedMag"] for star in fit_ids])
        (slope, intercept), _, rank, _ = np.linalg.lstsq(np.column_stack((xfit, np.ones(len(xfit)))), fit, rcond=None)
        if rank != 2:
            raise ValueError("Degenerate M51 color calibration")
        for_field = {}
        for name, frames, stars in (("M51", m51, test_ids), ("Leo", leo, leo_ids)):
            measured = np.array([[frame[star][key]["blueMinusRedMag"] for star in stars] for frame in frames])
            residual = measured-(intercept+slope*np.array([ref[star] for star in stars]))
            for_field[name] = {"medianBiasMag": np.median(residual, axis=1).tolist(),
                               "p90AbsErrorMag": np.quantile(abs(residual), .9, axis=1).tolist()}
        results[key] = {"m51Slope": float(slope), "m51InterceptMag": float(intercept), "prediction": for_field}
    report = {
        "schema": "BKL046_M51_LEO_BROADBAND_APERTURE_TRANSFER_V1",
        "inputPins": FILES,
        "commonAcrossAllRadiiAndPoses": True,
        "radiiNativePx": RADII,
        "m51FitStars": len(fit_ids),
        "m51TestStars": len(test_ids),
        "leoTestStars": len(leo_ids),
        "fixedAnnulusNativePx": [9, 13],
        "aperture6PreviousReportsReplayedExactly": True,
        "results": results,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
