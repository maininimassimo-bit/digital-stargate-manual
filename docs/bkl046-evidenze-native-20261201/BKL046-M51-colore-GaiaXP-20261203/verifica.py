import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys


FILES = {
    "bilinear": ("BKL046-M51-bilineare-20261203/riscontro.json", "cf29fae3c795d6b13680db3cbb9245e0d11ca8d3080a46f220765a7ab7be72b5"),
    "direct": ("BKL046-M51-fotometria-RAW-20261203/riscontro.json", "e912eb54b5e480d997e31d505dc701230f9d34728619f14f97f8411d291c6cfa"),
    "xp": ("BKL046-M51-GaiaXP-coorte-20261203/gavo.vot", "cb345729459e3a437cfc12cf038dc8072c1c04e42cadd94b40279fea78e69dc1"),
}
WINDOWS = ((440, 490), (610, 690))
SPLIT_TAG = "BKL046_M51_XP_COLOR_TRAIN_SPLIT_V1"
DRAWS = 4096
SEED = 46580


def read_pinned(root):
    results = {}
    for key, (name, pin) in FILES.items():
        raw = (root / name).read_bytes()
        if sha256(raw).hexdigest() != pin:
            raise ValueError(f"Frozen input differs: {name}")
        results[key] = raw
    return results


def evaluate(np, ref, observed, train, fit_kind):
    if fit_kind == "offset":
        slope = 1.
        intercept = np.median(observed[0, train] - ref[train])
    else:
        matrix = np.column_stack((ref[train], np.ones(train.sum())))
        (slope, intercept), _, rank, _ = np.linalg.lstsq(matrix, observed[0, train], rcond=None)
        if rank != 2:
            raise ValueError("Degenerate color calibration")
    residuals = observed[:, ~train] - (intercept + slope*ref[~train])[None, :]
    return {"slope": float(slope), "interceptMag": float(intercept)}, residuals


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np
    from astropy.io.votable import parse
    from astropy import units as u

    frozen = read_pinned(args.sources)
    direct, bilinear = (json.loads(frozen[k]) for k in ("direct", "bilinear"))
    if not bilinear["directRawMeasurementReplayedExactly"] or bilinear["inputPins"]["riscontro.json"] != FILES["direct"][1]:
        raise ValueError("The reconstruction was not bound to the same direct measurements")
    frames = {"direct": [f["stars"] for f in direct["frames"]], "bilinear": bilinear["frames"]}
    if any(len(f) != 3 for f in frames.values()):
        raise ValueError("Unexpected frame count")
    common = set.intersection(*(set(f) for group in frames.values() for f in group))
    stars = [key for key in common if all(f[key]["status"] == "MEASURED" for group in frames.values() for f in group)]
    if len(stars) != direct["commonMeasuredStars"] or len(stars) != bilinear["commonMeasuredStars"] or len(stars) != 58:
        raise ValueError("Frozen cohort differs")
    # Split by identity alone, without inspecting instrumental or reference color.
    stars.sort(key=lambda key: sha256(f"{SPLIT_TAG}:{key}".encode("ascii")).digest())
    train = np.arange(len(stars)) < len(stars)//2
    vtable = parse(BytesIO(frozen["xp"]), verify="exception")
    table_element = vtable.get_first_table()
    params = [p for p in table_element.params if p.name == "spectral"]
    if len(params) != 1 or str(params[0].unit) != "nm":
        raise ValueError("XP wavelength unit differs")
    wave = np.asarray(params[0].value, dtype=float)
    np.testing.assert_array_equal(wave, np.arange(400, 801, 10))
    table = table_element.to_table()
    if table["flux"].unit != u.W / (u.m**2*u.nm):
        raise ValueError("XP flux unit differs")
    spectra = {str(row["source_id"]): row["flux"] for row in table}
    flux = np.ma.stack([spectra[key] for key in stars]).filled(np.nan)
    if not np.isfinite(flux).all():
        raise ValueError("Missing or invalid XP samples in fixed cohort")
    observed = {method: np.array([[f[key]["blueMinusRedMag"] for key in stars] for f in group])
                for method, group in frames.items()}
    if not all(np.isfinite(v).all() for v in observed.values()):
        raise ValueError("Invalid Bayer color in fixed cohort")
    indexes = np.random.default_rng(SEED).integers((~train).sum(), size=(DRAWS, int((~train).sum())))
    comparisons = {}
    for shift in (-10, 0, 10):
        integrals = []
        for low, high in WINDOWS:
            mask = (wave >= low+shift) & (wave <= high+shift)
            integrals.append(np.trapezoid(flux[:, mask]*wave[mask], wave[mask], axis=1))
        if (np.asarray(integrals) <= 0).any():
            raise ValueError(f"Unsupported synthetic passband shift: {shift}")
        ref = -2.5 * np.log10(integrals[0]/integrals[1])
        fits = {}
        for kind in ("offset", "linear"):
            outputs = {method: evaluate(np, ref, colors, train, kind) for method, colors in observed.items()}
            first, second = (abs(outputs[key][1]) for key in ("direct", "bilinear"))
            paired = np.quantile(second[:, indexes], .9, axis=2) - np.quantile(first[:, indexes], .9, axis=2)
            fits[kind] = {
                "methods": {method: {"fit": coefficients,
                                     "heldOutP90Mag": np.quantile(abs(residuals), .9, axis=1).tolist(),
                                     "heldOutBiasMag": np.median(residuals, axis=1).tolist()}
                            for method, (coefficients, residuals) in outputs.items()},
                "heldOutStarsWithLowerBilinearError": (second < first).sum(axis=1).tolist(),
                "pairedBootstrapP05P95BilinearMinusDirectP90Mag": np.quantile(paired, [.05, .95], axis=1).T.tolist(),
            }
        comparisons[str(shift)] = fits
    result = {
        "schema": "BKL046_M51_GAIA_XP_SYNTHETIC_COLOR_V1",
        "inputs": FILES,
        "fitUsesOnlyFirstFrame": True,
        "splitTag": SPLIT_TAG,
        "fitIds": [key for key, flag in zip(stars, train, strict=True) if flag],
        "testIds": [key for key, flag in zip(stars, train, strict=True) if not flag],
        "nominalWindowsNm": WINDOWS,
        "bootstrapSeed": SEED,
        "bootstrapDraws": DRAWS,
        "comparisonsByShiftNm": comparisons,
        "measuredOpticalResponse": False,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
