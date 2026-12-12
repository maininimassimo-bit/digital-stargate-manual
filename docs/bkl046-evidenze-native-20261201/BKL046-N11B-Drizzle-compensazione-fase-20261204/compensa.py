from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
PHASE = BASE / "BKL046-N11B-Drizzle-origine-fase-20261204"
PHASE_CODE = "98b38fdab08c780a5f3ebf163c1e311941acd547d0a868e4e6676486002b8e5d"
DQ = BASE / "BKL046-N11B-Drizzle-DQ-geometria-20261204"
DQ_PIN = "fcade5d179afdef3d769d7175d4d276de02cfbe366db436484e536bb04a26eb9"
SAMPLE_TOL = 5e-5
WEIGHT_TOL = 5e-5
CONTRAST_TOL = .03


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def verify(path, pin):
    raw = path.read_bytes()
    need(digest(raw) == pin, f"COMPENSATION_PIN:{path.name}")
    return raw


def crop(geometry, np):
    need(geometry["scale"] == 2 and geometry["matrixDirection"] == 1, "COMPENSATION_SCOPE")
    phase = np.asarray(geometry["phaseDetectorPixels"], dtype=float)
    translation = np.asarray(geometry["translationOutputPixels"], dtype=int)
    need(phase.shape == translation.shape == (2,)
         and all(p in (0., -.25) for p in phase) and np.all(np.abs(translation) <= 3), "COMPENSATION_GEOMETRY")
    nominal = 32 + translation - 2*phase
    np.testing.assert_array_equal(nominal, geometry["referenceCenterOutputIndex"])
    center = np.floor(nominal).astype(int)
    start = center - 27
    need(np.all(start >= 0) and np.all(start + 55 <= 66), "COMPENSATION_CROP")
    displacement = (center-translation)/2 + phase - 16
    return phase, translation, start, displacement


def patch_sidecar(raw, delta, codec, np):
    et = codec["ET"]
    tag = codec["tag"]
    original = et.fromstring(raw)
    matrix = original.find(tag("AlignmentMatrix"))
    need(matrix is not None, "COMPENSATION_NO_MATRIX")
    original_string = matrix.text
    value = np.asarray(original_string.split(","), dtype=float).reshape((3, 3))
    np.testing.assert_array_equal(value[2], [0., 0., 1.])
    transform = np.eye(3)
    transform[:2, 2] = -delta
    amended = value @ transform
    matrix.text = ",".join(format(float(v), ".17g") for v in amended.flat)
    patched = et.tostring(original, encoding="utf-8", xml_declaration=True) + b"\n"
    check = et.fromstring(patched)
    new_text = check.find(tag("AlignmentMatrix")).text
    inverse = np.asarray(new_text.split(","), dtype=float).reshape((3, 3))
    check.find(tag("AlignmentMatrix")).text = original_string
    need(et.tostring(check) == et.tostring(et.fromstring(raw)), "COMPENSATION_CHANGED_OTHER_FIELDS")
    np.testing.assert_array_equal(codec["decode_mask"](raw, np), codec["decode_mask"](patched, np))
    np.testing.assert_array_equal(inverse, amended)
    direct_orig = np.linalg.inv(value)
    direct_amended = np.linalg.inv(inverse)
    np.testing.assert_allclose(direct_amended[:2, :2], direct_orig[:2, :2], rtol=0, atol=1e-14)
    np.testing.assert_allclose(direct_amended[:2, 2], direct_orig[:2, 2] + delta, rtol=0, atol=1e-14)
    return patched, direct_amended


def obtain(case, expected, assets, codec, drizzle, geo, variant, np):
    phase, translation, start, delta = crop(geo, np)
    corrections = {"compensated": delta, "uncorrected": np.zeros_like(delta), "wrongSign": -delta}
    corrected = corrections[variant]
    iy, ix = np.mgrid[:33, :33]
    grid = np.stack([ix, iy, np.ones_like(ix)], axis=-1)
    rates = {}
    observations = []
    measurements = {}
    for arm in expected["arms"]:
        mode, label = arm["mode"], arm["label"]
        xdrz = assets[case["sidecars"][mode][label]]
        source = assets[f"{case['source']}/{label}.xisf"]
        need((digest(xdrz), digest(source)) == (arm["xdrzSha256"], arm["sourceSha256"]), "COMPENSATION_INPUT")
        amended, direct = patch_sidecar(xdrz, corrected, codec, np)
        reference = grid @ direct[:2, :].T
        physical = np.ascontiguousarray(2*(reference-phase) + translation)
        mask = codec["decode_mask"](amended, np)
        image = codec["decode_xisf"](source, np)
        dz = drizzle(kernel="square", out_shape=(66,66), fillval="NaN")
        dz.add_image(image, exptime=1., pixmap=physical, pixfrac=case["pixfrac"], in_units="counts",
                     weight_map=((mask & 0x3f) == 0).astype("float32"))
        samples = np.asarray(arm["pixels"], dtype=int) + start
        x, y = samples.T
        need(np.all((samples >= 0) & (samples < 66)), "COMPENSATION_SAMPLE_ADDRESS")
        values = dz.out_img[y,x].astype(float)
        weights = dz.out_wht[y,x].astype(float)
        need(np.all(np.isfinite(values)) and np.all(weights>0), "COMPENSATION_SUPPORT")
        weights /= weights.max()
        measurements[mode, label] = (values,weights)
        observations.append(dict(mode=mode, label=label, sourceSha256=arm["sourceSha256"],
                                 originalXdrzSha256=arm["xdrzSha256"], compensatedXdrzSha256=digest(amended),
                                 sampleDelta=float(np.max(np.abs(values-arm["samples"]))),
                                 weightDelta=float(np.max(np.abs(weights-arm["normalizedWeights"])))))
        if label == "quiet":
            norm = expected["normalization"]
            rates[mode] = float(((values-norm["pedestal"])*norm["ratePerUnit"]) @ arm["areasArcsec2"] / norm["nominalArea"])
    for mode in rates:
        for a,b in zip(measurements[mode,"quiet"], measurements[mode,"dq-probe"], strict=True):
            np.testing.assert_array_equal(a,b)
    contrast = 100*(rates["registered"]-rates["reference"])/expected["normalization"]["detectorRate"]
    return dict(correctionDetectorPixels=corrected.tolist(), cropOriginOutputPixels=start.tolist(),
                contrastPp=contrast, contrastDeltaPp=contrast-expected["contrastPp"], maskedProbeLeak=0,
                maxSampleDelta=max(r["sampleDelta"] for r in observations),
                maxWeightDelta=max(r["weightDelta"] for r in observations), arms=observations)


def inside(row):
    return row["maxSampleDelta"] <= SAMPLE_TOL and row["maxWeightDelta"] <= WEIGHT_TOL and abs(row["contrastDeltaPp"]) <= CONTRAST_TOL


def main():
    report = Path(sys.argv[1])
    phase_source = PHASE / "misura.py"
    verify(phase_source, PHASE_CODE)
    phase_helper = runpy.run_path(str(phase_source))
    oracle_source = phase_helper["REFERENCE"] / "oracolo.py"
    verify(oracle_source, phase_helper["PIN"])
    oracle_base = runpy.run_path(str(oracle_source))
    codec_path = oracle_base["XDRZ"] / "verifica.py"
    helper_path = oracle_base["UNC"] / "verifica.py"
    verify(codec_path, oracle_base["CODEC"])
    verify(helper_path, oracle_base["UNC_CODE"])
    codec = runpy.run_path(str(codec_path))
    helper = runpy.run_path(str(helper_path))
    engine = helper["ENGINE"]
    for filename, pin in oracle_base["ENGINE_PINS"].items():
        verify(engine / "drizzle" / filename, pin)
    sys.path[:0] = [str(helper["RUNTIME"]), str(engine)]
    import numpy as np
    from drizzle.resample import Drizzle

    original_plan, assets = phase_helper["input_archive"](oracle_base)
    expected = phase_helper["oracle"]()
    cases = []
    dq_results = json.loads(verify(DQ / "riscontro.json", DQ_PIN))
    for example in dq_results["acceptedExamples"]:
        if example["addressing"] != "detector":
            continue
        geometry = example["geometry"][1]
        # All qualified integer translations must leave room for the frozen 55x55 logical grid.
        phases = geometry["phaseDetectorPixels"]
        for shift in product(range(-3,4), repeat=2):
            center = [32 + t-2*p for t,p in zip(shift, phases, strict=True)]
            crop({**geometry, "translationOutputPixels":list(shift), "referenceCenterOutputIndex":center}, np)
        for case in original_plan["cases"]:
            ident = (case["source"], case["phase"], case["pixfrac"])
            rows = {kind: obtain(case, expected[ident], assets, codec, Drizzle, geometry, kind, np)
                    for kind in ("compensated","uncorrected","wrongSign")}
            need(inside(rows["compensated"]), "COMPENSATION_ORACLE_TOLERANCE")
            if phases != [0., 0.]:
                need(not inside(rows["uncorrected"]), "COMPENSATION_UNCORRECTED_ACCEPTED")
                need(not inside(rows["wrongSign"]), "COMPENSATION_WRONG_SIGN_ACCEPTED")
            cases.append(dict(source=ident[0], aperturePhase=ident[1], pixfrac=ident[2],
                              witnessGeometry=geometry, variants=rows))
    need(len(cases)==32, "COMPENSATION_CASES")
    summary = dict(scientificCases=len(original_plan["cases"]), qualifiedSyntheticGeometryVariants=4,
                   comparisonsPerVariant=len(cases), compensatedPassing=len(cases),
                   uncorrectedRejected=sum(not inside(row["variants"]["uncorrected"]) for row in cases),
                   wrongSignRejected=sum(not inside(row["variants"]["wrongSign"]) for row in cases),
                   maximumCompensatedContrastDeltaPp=max(abs(r["variants"]["compensated"]["contrastDeltaPp"]) for r in cases),
                   maximumCompensatedSampleDelta=max(r["variants"]["compensated"]["maxSampleDelta"] for r in cases),
                   maximumCompensatedWeightDelta=max(r["variants"]["compensated"]["maxWeightDelta"] for r in cases))
    result = dict(schema="BKL046_N11B_DRIZZLE_PHASE_COMPENSATION_OFFLINE_V1", summary=summary, cases=cases,
                  dqReportSha256=DQ_PIN, inputSha256=oracle_base["PACKAGE"], oracleSha256=phase_helper["ORACLE_MEMBER"],
                  nativeExecutions=0, scientificClosures=0, admissionRequested=False)
    with report.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()