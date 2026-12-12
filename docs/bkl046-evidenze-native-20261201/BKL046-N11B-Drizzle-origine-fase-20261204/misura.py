from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from pathlib import Path
import runpy
import sys
import zipfile


HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parent / "BKL046-N11B-Drizzle-valutatore-PixInsight-20261204"
PIN = "229d862b0548da4836cf63e566e0e33d3bf9fa3d436f979c8cb044917784959c"
ORACLE_ARCHIVE = "5a1112ccafe3a0203582112216be64fefad7b0e2f2878419b850ea6d51b70c00"
ORACLE_MEMBER = "b8d16aa37604b5df8e1b679f9da80b519f62d0d28edb210965ca2260f0e54690"
LIMIT_PP = 0.03
OFFSETS = [(0., 0.)] + [pair for pair in product((-.5, 0., .5), repeat=2) if pair != (0., 0.)]


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs for {path.name}")
    return value


def input_archive(base):
    package = base["NATIVE"] / "N11B-Drizzle-ingressi-PixInsight.zip"
    with zipfile.ZipFile(BytesIO(checked(package, base["PACKAGE"]))) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        if set(archive.namelist()) != set(manifest) | {"manifest.json"} or len(archive.namelist()) != len(manifest) + 1:
            raise ValueError("Archive inventory mismatch")
        assets = {}
        for name, binding in manifest.items():
            raw = archive.read(name)
            if len(raw) != binding["bytes"] or sha256(raw).hexdigest() != binding["sha256"]:
                raise ValueError("Archive member differs")
            assets[name] = raw
    if sha256(assets["piano.json"]).hexdigest() != base["PLAN"]:
        raise ValueError("Frozen plan differs")
    return json.loads(assets["piano.json"]), assets


def oracle():
    with zipfile.ZipFile(BytesIO(checked(REFERENCE / "oracolo.zip", ORACLE_ARCHIVE))) as archive:
        if archive.namelist() != ["oracolo.json"]:
            raise ValueError("Wrong oracle member")
        raw = archive.read("oracolo.json")
    if sha256(raw).hexdigest() != ORACLE_MEMBER:
        raise ValueError("Oracle payload differs")
    return {(r["source"], r["phase"], r["pixfrac"]): r for r in json.loads(raw)["cases"]}


def measure(case, expected, offsets, matrices, assets, codec, circle_weights, np, drizzle):
    oy, ox = np.mgrid[-27:28, -27:28]
    iy, ix = np.mgrid[:33, :33]
    grid = np.stack([ix, iy, np.ones_like(ix)], axis=-1)
    results = []
    for dx, dy in offsets:
        fixed_rates = {}
        shifted_rates = {}
        samples_change = []
        weight_change = []
        dq_change = []
        # Observe at centers offset by [dx,dy] in units of one 0.025 arcsec output pixel.
        original_centers = np.stack([ox - case["phase"], oy - case["phase"]], axis=-1)
        shifted_centers = original_centers + [dx, dy]
        for mode, aperture in (("reference", case["fixedGridApertureOffsetArcsec"]), ("registered", [0., 0.])):
            fixed_areas = circle_weights(np, original_centers * case["scaleArcsec"], np.asarray(aperture))
            areas = circle_weights(np, shifted_centers * case["scaleArcsec"], np.asarray(aperture))
            valid_fixed = fixed_areas > 0
            valid_shifted = areas > 0
            matrix = matrices[(case["source"], case["phase"], mode)]
            reference = grid @ np.asarray(matrix["sourceToReference"])[:2, :].T
            pixmap = np.ascontiguousarray((reference - 16.) * case["relativeScale"] + 27. - [dx, dy])
            captured = {}
            for label in ("quiet", "dq-probe"):
                path = case["sidecars"][mode][label]
                xdrz = assets[path]
                elt = codec["ET"].fromstring(xdrz).find(codec["tag"]("AlignmentMatrix"))
                serialized = np.array(elt.text.split(","), dtype=float).reshape(3, 3)
                np.testing.assert_array_equal(serialized, matrix["candidateSerializedReferenceToSource"])
                stamp = codec["decode_mask"](xdrz, np)
                image = codec["decode_xisf"](assets[f"{case['source']}/{label}.xisf"], np)
                dz = drizzle(kernel="square", out_shape=ox.shape, fillval="NaN")
                dz.add_image(image, exptime=1., pixmap=pixmap, pixfrac=case["pixfrac"], in_units="counts",
                             weight_map=((stamp & 0x3f) == 0).astype("float32"))
                footprint = valid_fixed | valid_shifted
                if not (np.all(np.isfinite(dz.out_img[footprint])) and np.all(dz.out_wht[footprint] > 0)):
                    raise ValueError("Incomplete aperture coverage")
                captured[label] = (dz.out_img.copy(), dz.out_wht.copy())
            quiet, weight = captured["quiet"]
            probe, probe_weight = captured["dq-probe"]
            dq_change.append(max(float(np.max(np.abs(quiet[footprint] - probe[footprint]))),
                                 float(np.max(np.abs(weight[footprint] - probe_weight[footprint])))))
            current = quiet[valid_fixed].astype(float)
            current_weight = weight[valid_fixed].astype(float)
            current_weight /= current_weight.max()
            exp = next(arm for arm in expected["arms"] if arm["label"] == "quiet" and arm["mode"] == mode)
            gy, gx = np.nonzero(valid_fixed)
            np.testing.assert_array_equal(np.stack([gx, gy], axis=-1), exp["pixels"])
            samples_change.append(float(np.max(np.abs(current - exp["samples"]))))
            weight_change.append(float(np.max(np.abs(current_weight - exp["normalizedWeights"]))))
            scale = case["ratePerXisfUnit"] / .05**2
            fixed_rates[mode] = float((current - case["pedestal"]) @ fixed_areas[valid_fixed] * scale)
            shifted_rates[mode] = float((quiet[valid_shifted].astype(float) - case["pedestal"]) @ areas[valid_shifted] * scale)
        denom = case["detectorRateAreaNormalized"]
        fixed = 100 * (fixed_rates["registered"] - fixed_rates["reference"]) / denom
        corrected = 100 * (shifted_rates["registered"] - shifted_rates["reference"]) / denom
        original = expected["contrastPp"]
        results.append(dict(offsetOutputPixels=[dx, dy], fixedApertureWeightsContrastPp=fixed,
                            recomputedApertureWeightsContrastPp=corrected, fixedDeltaPp=fixed-original,
                            recomputedDeltaPp=corrected-original, maxOracleSampleDelta=max(samples_change),
                            maxOracleWeightDelta=max(weight_change), maxUnmaskedDqProbeLeak=max(dq_change)))
    zero = results[0]
    if not (abs(zero["fixedDeltaPp"]) <= 2e-6 and abs(zero["recomputedDeltaPp"]) <= 2e-6
            and zero["maxOracleSampleDelta"] <= 1e-8 and zero["maxOracleWeightDelta"] <= 1e-8):
        raise ValueError(f"Zero-offset oracle replay differs: {zero}")
    if any(row["maxUnmaskedDqProbeLeak"] != 0 for row in results):
        raise ValueError("Perturbation escaped the simulated DQ mask")
    return dict(source=case["source"], phase=case["phase"], pixfrac=case["pixfrac"],
                zeroOffsetContrastPp=expected["contrastPp"], results=results)


def main():
    source = REFERENCE / "oracolo.py"
    checked(source, PIN)
    base = runpy.run_path(str(source))
    codec_path = base["XDRZ"] / "verifica.py"
    helper_path = base["UNC"] / "verifica.py"
    checked(codec_path, base["CODEC"])
    checked(helper_path, base["UNC_CODE"])
    codec = runpy.run_path(str(codec_path))
    helper = runpy.run_path(str(helper_path))
    engine = helper["ENGINE"]
    for filename, pin in base["ENGINE_PINS"].items():
        checked(engine / "drizzle" / filename, pin)
    sys.path[:0] = [str(helper["RUNTIME"]), str(engine)]
    import numpy as np
    from drizzle.resample import Drizzle

    plan, assets = input_archive(base)
    reference = oracle()
    matrices = {(m["source"], m["phase"], m["mode"]): m for m in plan["matrices"]}
    cases = [measure(c, reference[(c["source"], c["phase"], c["pixfrac"])], OFFSETS,
                     matrices, assets, codec, helper["circle_weights"], np, Drizzle) for c in plan["cases"]]
    if len(cases) != len(reference) or len(cases) != 8:
        raise ValueError("Unexpected case count")
    rows = [r for case in cases for r in case["results"][1:]]
    corners = [r for r in rows if all(axis != 0 for axis in r["offsetOutputPixels"])]
    # Only the four corners are compatible with the assumed symmetric two-axis convention.
    summary = dict(scientificCases=len(cases), perturbedCases=len(rows), cornerCases=len(corners),
                   decisionTolerancePp=LIMIT_PP,
                   fixedOutsideTolerance=sum(abs(r["fixedDeltaPp"]) > LIMIT_PP for r in corners),
                   correctedOutsideTolerance=sum(abs(r["recomputedDeltaPp"]) > LIMIT_PP for r in corners),
                   cornerMaxFixedDeltaPp=max(abs(r["fixedDeltaPp"]) for r in corners),
                   cornerMaxCorrectedDeltaPp=max(abs(r["recomputedDeltaPp"]) for r in corners))
    result = dict(schema="BKL046_N11B_DRIZZLE_PHASE_GEOMETRY_SENSITIVITY_V1",
                  upstream=dict(oracleSourceSha256=PIN, oracleMemberSha256=ORACLE_MEMBER,
                                numericInputArchiveSha256=base["PACKAGE"], numericInputPlanSha256=base["PLAN"]),
                  testedModel=dict(outputCenterForDetectorPixel16=32.5,
                                   candidateOffsetOutputPixelsPerAxis=[-.5,.5],
                                   candidateOffsetArcsecPerAxis=[-.0125,.0125]),
                  report=summary, cases=cases, testOnly=True, nativeExecutions=0, scientificClosures=0)
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()