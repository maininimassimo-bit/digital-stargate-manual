import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys


LOCAL = {
    "flags.adql": "9cb4b63ec9a9e3c0f12251267f63fc377651d277551428e10cc08aedf6eb42ab",
    "esa.vot": "66a2a20bedf2c0a8716a47905c3f1094a72c36d87b0505eb8b6cfe4b044051fd",
    "bp-rp.adql": "0be707cf376294f94a867519453a40c341479b463c9427ca2cf613ee2fd55b56",
    "bp-rp.vot": "6af52da0844852cfc09d49e1f4eb3d7c5246ebc7df2536e6c18e43871672b235",
}
ARCHIVED = {
    "leoPlate": ("BKL046-Leo-Gaia-20261203/riscontro.json", "91015d01fe823bce12ecbbbf678248abec44eef0394e547625197e8a6f3db195"),
    "leoColor": ("BKL046-Leo-trasferimento-cromatico-20261203/riscontro.json", "a53aa444bc56b0ca8e843e9edf0642d38cf73c0d7f0e33bf2d453002d5340738"),
    "gavo": ("BKL046-Leo-trasferimento-cromatico-20261203/gavo-xp.vot", "f08b1aa0d1b72a494240f70b68586508e2712b777df00e74fcd1189adc94d18f"),
    "m51Split": ("BKL046-M51-colore-GaiaXP-20261203/riscontro.json", "21b425374b071bb126738ceb2bf9401820431274e1660c59c1c3ce64c15aa9f1"),
    "m51Direct": ("BKL046-M51-fotometria-RAW-20261203/riscontro.json", "e912eb54b5e480d997e31d505dc701230f9d34728619f14f97f8411d291c6cfa"),
    "m51Bilinear": ("BKL046-M51-bilineare-20261203/riscontro.json", "cf29fae3c795d6b13680db3cbb9245e0d11ca8d3080a46f220765a7ab7be72b5"),
}
METHODS = ("direct", "bilinear")


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Frozen source differs: {path.name}")
    return raw


def fit_compare(np, predictor, training, testing, series):
    xfit = np.array([predictor[key] for key in training])
    yfit = np.array([series["m51"][0][key]["blueMinusRedMag"] for key in training])
    (slope, zero), _, rank, _ = np.linalg.lstsq(np.column_stack((xfit, np.ones(len(xfit)))), yfit, rcond=None)
    if rank != 2:
        raise ValueError("Degenerate M51 calibration")
    result = {"slope": float(slope), "zeroMag": float(zero), "m51TrainingBpRpRange": [float(xfit.min()), float(xfit.max())]}
    for label, (field, ids) in testing.items():
        colors = np.array([[frame[key]["blueMinusRedMag"] for key in ids] for frame in series[field]])
        x = np.array([predictor[key] for key in ids])
        errors = colors-(zero+slope*x)
        result[label] = {"stars": len(ids), "outOfM51TrainingBpRpRange": int(((x < xfit.min()) | (x > xfit.max())).sum()),
                         "heldOutP90Mag": np.quantile(abs(errors), .9, axis=1).tolist(),
                         "heldOutMedianBiasMag": np.median(errors, axis=1).tolist()}
    return result


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np
    from astropy.io.votable import parse

    def table(raw):
        v = parse(BytesIO(raw), verify="exception")
        status = [i.value for res in v.resources for i in res.infos if i.name == "QUERY_STATUS"]
        if status != ["OK"]:
            raise ValueError(f"TAP query did not succeed: {status}")
        return v.get_first_table().to_table()

    base = Path(__file__).parent
    local = {name: pinned(base / name, digest) for name, digest in LOCAL.items()}
    frozen = {key: pinned(args.sources / path, digest) for key, (path, digest) in ARCHIVED.items()}
    data = {key: json.loads(raw) for key, raw in frozen.items() if key != "gavo"}
    leo_ids = set(data["leoPlate"]["heldOutIdsCommonToThreeFrames"])
    m51_ids = set(data["m51Split"]["fitIds"] + data["m51Split"]["testIds"])
    flags = table(local["esa.vot"])
    broad = table(local["bp-rp.vot"])
    official = {str(r["SOURCE_ID"]): (bool(r["has_xp_continuous"]), bool(r["has_xp_sampled"])) for r in flags}
    if len(official) != len(flags) or set(official) != leo_ids:
        raise ValueError("ESA flags do not cover the exact independent cohort")
    if any(np.ma.getmaskarray(flags[key]).any() for key in ("has_xp_continuous", "has_xp_sampled")):
        raise ValueError("Unknown availability flag in the required cohort")
    gavo = {str(key) for key in table(frozen["gavo"])["source_id"]}
    cont = {key for key, (continuous, _) in official.items() if continuous}
    sampled = {key for key, (_, sampled) in official.items() if sampled}
    if len(leo_ids) != 53 or len(m51_ids) != 58 or leo_ids & m51_ids:
        raise ValueError("Unexpected cross-field cohort")
    record_ids = {str(r["SOURCE_ID"]) for r in broad}
    if len(record_ids) != len(broad) or record_ids != leo_ids | m51_ids:
        raise ValueError("Broadband catalog cohort differs")
    bp_rp = {str(r["SOURCE_ID"]): float(r["bp_rp"]) for r in broad
             if not np.ma.is_masked(r["bp_rp"]) and np.isfinite(r["bp_rp"])}
    leo_frames = data["leoColor"]["reportFrames"]
    measured = sorted([key for key in leo_ids if key in bp_rp and all(
        frame[key][method]["status"] == "MEASURED" for frame in leo_frames for method in METHODS)], key=int)
    training = data["m51Split"]["fitIds"]
    if not m51_ids <= set(bp_rp) or len(measured) < 30:
        raise ValueError("Insufficient independent broadband measurements")
    tests = {
        "M51": ("m51", data["m51Split"]["testIds"]),
        "LeoAll": ("leo", measured),
        "LeoWithGavoXP": ("leo", [key for key in measured if key in gavo]),
        "LeoWithoutGavoXP": ("leo", [key for key in measured if key not in gavo]),
    }
    previous = {"direct": [frame["stars"] for frame in data["m51Direct"]["frames"]],
                "bilinear": data["m51Bilinear"]["frames"]}
    fits = {
        method: fit_compare(np, bp_rp, training, tests,
                            {"m51": previous[method], "leo": [{key: value[method] for key, value in frame.items()}
                                                             for frame in leo_frames]})
        for method in METHODS
    }
    result = {
        "schema": "BKL046_LEO_ESA_XP_AVAILABILITY_AND_BROADBAND_TRANSFER_V1",
        "localPins": LOCAL,
        "archivedPins": ARCHIVED,
        "leoGaiaSources": len(leo_ids),
        "esaHasContinuous": len(cont),
        "esaHasSampled": len(sampled),
        "gavoReturned": len(gavo),
        "esaContinuousWithoutGavo": sorted(cont-gavo, key=int),
        "esaSampledWithoutGavo": sorted(sampled-gavo, key=int),
        "gavoWithoutEsaContinuous": sorted(gavo-cont, key=int),
        "leoBroadbandAllThreePoses": len(measured),
        "fitsM51FirstFrameOnly": fits,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
