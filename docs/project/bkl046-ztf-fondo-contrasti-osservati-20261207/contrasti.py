"""Compare observed ZTF residual contrasts across frozen donor-mask rules."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys

DRIVER = "7e6d286cf6124da4d8bb00443478c1619005104b65c740820215f371902fb687"
CONSENSUS = "caaef4638e612084bf8c517dec3edddec9ca2f4894eabb8a4bf6ffc428e6f02a"
RULES = ("unmasked", "twoOfThree", "threeOfThree")


def read(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name}: pin differs")
    return value


def scales(root, field, roster, night_ids, fits, np):
    paths = {r["referenceId"]: r for r in roster["inputs"] if r["field"] == field and r["role"] == "science"}
    if set(paths) != set(night_ids):
        raise ValueError("Incomplete zero-point roster")
    info = []
    for night in night_ids:
        entry = paths[night]
        path = root/"ritagli"/entry["path"]
        if len(read(path, entry["sha256"])) != entry["bytes"]:
            raise ValueError("Zero-point FITS file changed")
        h = fits.getheader(path, 0)
        if (h["FILTER"], h["BUNIT"], h["EXPTIME"]) != ("ZTF_r", "Data Value", 30.):
            raise ValueError("Unexpected band, unit or integration exposure")
        info.append(dict(id=night, magZP=float(h["MAGZP"]), seeing=float(h["SEEING"])))
    if not np.isfinite([(r["magZP"], r["seeing"]) for r in info]).all():
        raise ValueError("Invalid photometric metadata")
    factor = 10.**((info[0]["magZP"] - np.array([r["magZP"] for r in info]))/2.5)
    return info, factor


def measure_field(field, root, roster, visits, baseline, env, unanimous):
    np = env["np"]
    tools = env["tools"]
    x, y, common, nights, _ = tools["maps"](visits)
    xs, ys = x[common], y[common]
    night_ids = [v[0] for v in visits]
    if len(common) != baseline["commonCells"] or night_ids != baseline["nightIds"]:
        raise ValueError("Changed field or night roster")
    design = tools["plane_basis"](xs, ys)
    original = np.asarray([[np.median(n[i][1]) for i in common] for n in nights])
    info, factor = scales(root, field, roster, night_ids, tools["fits"], np)
    funcs = (lambda *_: np.zeros_like(original, dtype=bool), env["env"]["three_night_masks"], unanimous)
    masks = [fn(original, design, xs, ys) for fn in funcs]
    if np.any(masks[-1] & ~masks[1]):
        raise ValueError("Unanimity is not a mask subset")
    for fn, actual in zip(funcs, masks, strict=True):
        for hold in range(len(nights)):
            changed = original.copy()
            changed[hold] += 100 * np.sin(xs)
            if not np.array_equal(fn(changed, design, xs, ys)[hold], actual[hold]):
                raise ValueError("Held night changed its mask")
    models = {}
    residual = env["env"]["residual"]
    for rule, panel in zip(RULES, masks, strict=True):
        estimates = [residual(n, design, mask) for n, mask in zip(original, panel, strict=True)]
        if any(result is None for result in estimates):
            raise ValueError("Original night support is insufficient for affine fit")
        models[rule] = np.asarray(estimates)
    cases = []
    for key, case in baseline["cases"].items():
        width = int(key.split("/")[-1].removesuffix("px"))
        aperture = tools["filament"](xs, ys, case["centerXY"], width) >= np.exp(-2.)
        if aperture.sum() != case["apertureCommonCells"]:
            raise ValueError("Aperture geometry changed")
        if aperture.sum() < 4:
            cases.append(dict(profile=key, state="APERTURE_SUPPORT_INSUFFICIENT", cells=int(aperture.sum())))
            continue
        scores = {}
        original_contrast = models["unmasked"][:, aperture].mean(axis=1)
        for rule, values in models.items():
            raw = values[:, aperture].mean(axis=1)
            calibrated = raw*factor
            diff_raw = [float(abs(a-b)) for a,b in combinations(raw,2)]
            diff_cal = [float(abs(a-b)) for a,b in combinations(calibrated,2)]
            scores[rule] = dict(rawContrast=raw.tolist(), calibratedContrast=calibrated.tolist(),
                signStable=bool((raw > 0).all() or (raw < 0).all()),
                nightSignsChangedFromUnmasked=int((np.sign(original_contrast)!=np.sign(raw)).sum()),
                pairAbsContrastDifferences=diff_cal,
                rawPairAbsContrastDifferenceMedian=float(np.median(diff_raw)),
                pairAbsContrastDifferenceMedian=float(np.median(diff_cal)))
        cases.append(dict(profile=key, cells=int(aperture.sum()), state="MEASURED", scores=scores))
    records = [r for r in cases if r["state"] == "MEASURED"]
    totals = {}
    for rule in RULES:
        values = [r["scores"][rule] for r in records]
        a = [r["scores"]["unmasked"]["pairAbsContrastDifferenceMedian"] for r in records]
        b = [v["pairAbsContrastDifferenceMedian"] for v in values]
        totals[rule] = dict(stableSigns=sum(v["signStable"] for v in values),
            signChanges=sum(v["nightSignsChangedFromUnmasked"] for v in values),
            lowerNightPairMedianComparedWithUnmasked=sum(y < x - 1e-12 for x,y in zip(a,b,strict=True)),
            higherNightPairMedianComparedWithUnmasked=sum(y > x + 1e-12 for x,y in zip(a,b,strict=True)),
            descriptiveMedianOfAperturePairMedians=float(np.median(b)))
    return dict(observedNights=info, normalization=factor.tolist(), commonCells=len(common),
                measured=len(records), rejected=len(cases)-len(records),
                maskedCells={name: data.sum(axis=1).tolist() for name,data in zip(RULES,masks,strict=True)},
                cases=cases, totals=totals)


def main(source, previous, runtime, injection, mask, cygnus, donor, consensus, morphology, work):
    sys.path.insert(0,str(runtime))
    path = morphology / "morfologie.py"
    read(path, DRIVER)
    ops = runpy.run_path(str(path))
    env = ops["helpers"](source, previous, runtime, injection, mask, cygnus, donor, work)
    py = consensus / "accordo.py"
    read(py, CONSENSUS)
    unanimous = runpy.run_path(str(py))["new_rule"](env["np"], mask / "maschera.py")
    results = {}
    for field in ("Orion", "M20", "Cygnus"):
        external = field == "Cygnus"
        acquisition = env["third_acq"] if external else env["tools"]["acquisition"]
        root = cygnus if external else source
        visits = env["load_field"](root, field, acquisition)
        base = env["third"]["baselineInjections"] if external else env["env"]["baseline"]["fields"][field]
        results[field] = measure_field(field, root, acquisition, visits, base, env, unanimous)
    return dict(schema="BKL046_ZTF_OBSERVED_DIFFUSE_MASK_REPEATABILITY_V1", fields=results,
                noSyntheticSignalAdded=True, absoluteTruthAvailable=False, heldNightMaskIndependenceChecked=True,
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*(Path(k) for k in sys.argv[1:])), indent=2, sort_keys=True, allow_nan=False))
