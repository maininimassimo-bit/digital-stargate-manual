import argparse
import ast
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


PINS = {
    "leoPlate": "91015d01fe823bce12ecbbbf678248abec44eef0394e547625197e8a6f3db195",
    "leoAcquisition": "692c16c9ef34b6b114e0b1f2bb763ec276d76758e0d03da674e4bace48f3292e",
    "xpQuery": "2baa5f8b4bcc720204451344009f7b3dc5471ac3aa2b4499b42fb0795d515a11",
    "xpTable": "f08b1aa0d1b72a494240f70b68586508e2712b777df00e74fcd1189adc94d18f",
    "cameraProgram": "fd5310881095e52ece2b9c055f74d99ff85c3ba1f303c08a9875344f8b288d56",
    "m51CameraReport": "7afcc6dd7188b29474492163672734af3b08446f0931a7b2a561d45761404ff8",
    "m51Split": "21b425374b071bb126738ceb2bf9401820431274e1660c59c1c3ce64c15aa9f1",
    "directProgram": "c5b556069050659f027a4ee5e17d353a9deabf2b13d3f5497c444e2cdc2f6fc8",
    "bilinearProgram": "a5228a3ed1cf6e1c27020b6f45764b650ed1abec064e744038e0c2494d9f2fed",
    "greenPeaks": "9017af68d1fedc5867bb841b3d5c9a55ea56d2adc275cdf90939727d4779b5af",
    "peakConfig": "58b7f521ad2a77f7a1c63968fbc85dc2da44cc043a34d4f239920724c2cb1489",
    "wheel": "fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562",
}
METHODS = ("direct", "bilinear")


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Frozen source differs: {path.name}")
    return raw


def imported(path, key):
    ns = {"__name__": "frozen_" + key}
    exec(compile(pinned(path, PINS[key]), str(path), "exec"), ns)
    return ns


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "vc", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np
    from astropy.io.votable import parse
    from astropy import units as u

    def require(ok, message):
        if not ok:
            raise ValueError(message)

    sources = args.sources
    plate = json.loads(pinned(sources / "BKL046-Leo-Gaia-20261203/riscontro.json", PINS["leoPlate"]))
    candidate_ids = plate["heldOutIdsCommonToThreeFrames"]
    m51 = json.loads(pinned(sources / "BKL046-M51-colore-GaiaXP-20261203/riscontro.json", PINS["m51Split"]))
    require(len(candidate_ids) == len(set(candidate_ids)) == 53 and
            not set(candidate_ids) & set(m51["fitIds"] + m51["testIds"]), "Leo cohort is not independent of M51")
    here = Path(__file__).parent
    query = pinned(here / "leo-xp.adql", PINS["xpQuery"]).decode("ascii").strip()
    expected = ("SELECT source_id, flux, flux_error FROM gdr3spec.spectra WHERE source_id IN ("
                + ",".join(sorted(candidate_ids, key=int)) + ") ORDER BY source_id")
    require(query == expected, "XP query cohort differs")
    votable = parse(BytesIO(pinned(here / "gavo-xp.vot", PINS["xpTable"])), verify="exception")
    status = [item.value for res in votable.resources for item in res.infos if item.name == "QUERY_STATUS"]
    entry = votable.get_first_table()
    table = entry.to_table()
    params = [p for p in entry.params if p.name == "spectral"]
    require(status == ["OK"] and len(params) == 1 and str(params[0].unit) == "nm"
            and table["flux"].unit == u.W/(u.m**2*u.nm), "Invalid XP catalog or units")
    wave = np.arange(400, 801, 10)
    np.testing.assert_array_equal(params[0].value, wave)
    xp = {str(row["source_id"]): row["flux"] for row in table}
    require(len(xp) == len(table) and set(xp) <= set(candidate_ids), "Unexpected XP membership")

    original = sources / "BKL046-Leo-RAW-indipendente-20261203/originali"
    receipt = json.loads(pinned(original / "acquisizione.json", PINS["leoAcquisition"]))
    lab_dir = sources / "BKL046-M51-risposta-EOS6D-20261203"
    lab = imported(lab_dir / "verifica.py", "cameraProgram")
    curve, _ = lab["replay_curve"](np, lab["checked"](lab_dir, lab["CAMERA_PINS"]))
    m51_zeros = json.loads(pinned(lab_dir / "riscontro.json", PINS["m51CameraReport"]))["results"]["irradiance400to720"]["offset"]["methods"]
    direct_dir = sources / "BKL046-M51-fotometria-RAW-20261203"
    direct = imported(direct_dir / "verifica.py", "directProgram")
    bilinear = imported(sources / "BKL046-M51-bilineare-20261203/verifica.py", "bilinearProgram")
    bilinear["verify_interpolation"](np)
    matcher = sources / "BKL046-M51-associazioni-stellari-v1"
    config = json.loads(pinned(matcher / "protocollo.json", PINS["peakConfig"]))
    center = np.array(config["detectorShapeYX"][::-1])/4
    peaks_file = pinned(matcher / "misura.py", PINS["greenPeaks"])
    nodes = [node for node in ast.parse(peaks_file).body if isinstance(node, ast.FunctionDef) and node.name == "stars"]
    require(len(nodes) == 1, "Missing frozen green peak selector")
    peak_reader = {"np": np, "plan": config, "center": center, "require": require}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "frozen_green_centroids", "exec"), peak_reader)

    report_frames = []
    with TemporaryDirectory(prefix="bkl046-leo-photometry-", ignore_cleanup_errors=True) as directory:
        wheel = pinned(direct_dir / "rawpy-0.25.1-cp312-cp312-win_amd64.whl", PINS["wheel"])
        with ZipFile(BytesIO(wheel)) as archive:
            archive.extractall(directory)
        sys.path.insert(0, directory)
        with os.add_dll_directory(str(Path(directory)/"rawpy")), os.add_dll_directory(str(args.vc)):
            import rawpy
            require(rawpy.__version__ == "0.25.1" and rawpy.libraw_version == (0, 21, 4), "Unexpected decoder")
            for sample, astro in zip(receipt["samples"], plate["frames"], strict=True):
                require(sample["sha256"] == astro["sha256"], "Plate refers to different pixels")
                raw = pinned(original / sample["file"], sample["sha256"])
                with rawpy.imread(BytesIO(raw)) as camera:
                    image, colors = camera.raw_image_visible, camera.raw_colors_visible
                    np.testing.assert_array_equal(colors[:2, :2], [[0, 1], [3, 2]])
                    peaks = 2*(peak_reader["stars"](image, camera.white_level)+center)+.5
                    limits = camera.camera_white_level_per_channel
                    require(limits == [12507]*4, "Unexpected per-channel decoder limit")
                    frame_rows = {}
                    for key in candidate_ids:
                        xy = astro["gaiaCentroidsNativeXY"]["test"][key]
                        observed = direct["photometry"](np, image, colors, xy, peaks, limits)
                        reconstructed = {"status": "DIRECT_FILTER_EXCLUDED"}
                        if observed["status"] == "MEASURED":
                            reconstructed = bilinear["measure"](np, image, xy, limits, 6, (9, 13))
                        frame_rows[key] = {"direct": observed, "bilinear": reconstructed}
                report_frames.append(frame_rows)

    fitted_cohort = [key for key in candidate_ids if key in xp and all(
        frame[key][method]["status"] == "MEASURED" for frame in report_frames for method in METHODS)]
    fitted_cohort.sort(key=int)
    filters = [{method: dict(Counter(row[method]["status"] for row in frame.values()))
                for method in METHODS} for frame in report_frames]
    require(len(fitted_cohort) >= 15, "Insufficient matched stars for the fixed-zero comparison")
    bands = wave <= 720
    spectrum = np.ma.stack([xp[key] for key in fitted_cohort]).filled(np.nan)
    require(np.isfinite(spectrum).all(), "Invalid Gaia XP sample")
    blue, red = [np.trapezoid(spectrum[:, bands]*np.interp(wave[bands], curve[:, 0], curve[:, channel]),
                              wave[bands], axis=1) for channel in (3, 1)]
    require((blue > 0).all() and (red > 0).all(), "Nonpositive weighted XP flux")
    reference = -2.5 * np.log10(blue/red)
    comparisons, errors = {}, {}
    for method in METHODS:
        pixels = np.array([[frame[key][method]["blueMinusRedMag"] for key in fitted_cohort] for frame in report_frames])
        residual = pixels-reference
        remote_zero = m51_zeros[method]["fit"]["interceptMag"]
        fixed = residual-remote_zero
        errors[method] = abs(fixed)
        comparisons[method] = {
            "m51FixedZeroMag": remote_zero,
            "heldOutP90MagWithM51Zero": np.quantile(abs(fixed), .9, axis=1).tolist(),
            "heldOutMedianBiasMagWithM51Zero": np.median(fixed, axis=1).tolist(),
        }
    count = len(fitted_cohort)
    draws = np.random.default_rng(m51["bootstrapSeed"]).integers(count, size=(m51["bootstrapDraws"], count))
    delta = np.quantile(errors["bilinear"][:, draws], .9, axis=2)-np.quantile(errors["direct"][:, draws], .9, axis=2)
    report = {
        "schema": "BKL046_LEO_COLOR_TRANSFER_FROM_M51_V1",
        "inputPins": PINS,
        "astrometricCandidates": len(candidate_ids),
        "gaiaXpReturned": len(xp),
        "starsMeasuredInAllFramesBothMethods": len(fitted_cohort),
        "minimumStarsForIndependentLocalCalibrationAndTest": 30,
        "localCalibrationFitted": False,
        "testIds": fitted_cohort,
        "statusCountsByFrame": filters,
        "reportFrames": report_frames,
        "comparisons": comparisons,
        "bootstrapP05P95BilinearMinusDirectP90Mag": np.quantile(delta, [.05, .95], axis=1).T.tolist(),
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
