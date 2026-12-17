"""Cross-fit observed diffuse-source masks from the three other ZTF nights."""
from hashlib import sha256
import json
from pathlib import Path
import sys

DRIVER_PIN = "3a627f92bb71cd9877e4280aaa4ac9769f449e1d77cbf9cb15fc278c83ac7c86"
BASELINE_PIN = "9bedd12e3fd8643cac1ead73407ea719d40ab15169d2b3dd29884a9352320fe7"

def read(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"{path.name}: pin differs")
    return raw.decode("utf-8-sig")

source, previous, runtime, injection, output = map(Path, sys.argv[1:])
driver = injection / "inietta.py"
text = read(driver, DRIVER_PIN)
baseline = json.loads(read(injection / "riscontro.json", BASELINE_PIN))
# Load the pinned imports, exact input checks, WCS and injection helpers.
begin = text.index("source, previous, runtime, output =")
end = text.index("def analyze(")
helpers_env = {"__name__": "pinned_filament_helpers"}
setup = text[:begin] + text[begin:end].split("\n", 1)[1]
helpers_env.update(source=source, previous=previous, runtime=runtime, output=output)
exec(compile(setup, str(driver), "exec"), helpers_env)
np = helpers_env["np"]

def three_night_masks(levels, design, x, y):
    residual = levels - (design @ np.linalg.lstsq(design, levels.T, rcond=None)[0]).T
    centered = residual - np.median(residual, axis=1, keepdims=True)
    robust_scale = 1.4826*np.median(np.abs(centered), axis=1)
    if np.any(robust_scale <= 0):
        raise ValueError("Nonpositive residual scale")
    above = centered / robust_scale[:, None] > 2.0
    indices = {(a, b): i for i, (a, b) in enumerate(zip(x, y, strict=True))}
    neighbors = [np.asarray([indices[neighbor] for neighbor in
                            ((a, b), (a-64, b), (a+64, b), (a, b-64), (a, b+64)) if neighbor in indices])
                 for a, b in zip(x, y, strict=True)]
    masks = []
    for held in range(4):
        corroborated = np.delete(above, held, axis=0).sum(axis=0) >= 2
        masks.append(np.asarray([corroborated[j].any() for j in neighbors]))
    return np.asarray(masks)

def residual(level, design, masked):
    use = ~masked
    if use.sum() < 12 or np.linalg.matrix_rank(design[use]) != 3:
        return None
    fit = np.linalg.lstsq(design[use], level[use], rcond=None)[0]
    return level - design @ fit

def crosscheck_mask_independence(levels, design, x, y, masks):
    for held in range(4):
        changed = levels.copy()
        changed[held] += 100 * np.sin(x)
        candidate = three_night_masks(changed, design, x, y)[held]
        if not np.array_equal(candidate, masks[held]):
            raise ValueError("Held night affected its mask")

def evaluate_morphology(nights, common, design, x, y, case, width, original, original_masks, original_fits):
    filament = helpers_env["filament"]
    center = case["centerXY"]
    expected = filament(x, y, center, width)
    aperture = expected >= np.exp(-2.)
    truth = expected >= np.exp(-3.125)
    if aperture.sum() != case["apertureCommonCells"]:
        raise ValueError("Changed aperture")
    measurements = {}
    for amplitude in helpers_env["AMPLITUDES"]:
        key = str(amplitude)
        earlier = case["amplitudes"][key]
        if earlier["state"] != "MEASURED":
            measurements[key] = {"state": earlier["state"]}
            continue
        injected = np.asarray([[np.median(raw + amplitude*filament(*xy, center, width))
                                for xy, raw in (n[i] for i in common)] for n in nights])
        actual = injected-original
        all_cells = np.ones(len(x), dtype=bool)
        control = helpers_env["fit_response"](actual, design, all_cells, aperture)
        np.testing.assert_allclose(control["fluxRatioByNight"], earlier["affineAllCells"]["fluxRatioByNight"],
                                   rtol=0, atol=1e-12)
        masks = three_night_masks(injected, design, x, y)
        details = []
        for j in range(len(nights)):
            older, newer = original_masks[j], masks[j]
            shape = {"baselineMaskCells": int(older.sum()), "injectedMaskCells": int(newer.sum()),
                     "newlyMaskedCellsInsideTruth": int((newer & ~older & truth).sum()),
                     "newlyMaskedCellsOutsideTruth": int((newer & ~older & ~truth).sum()),
                     "removedMaskCells": int((older & ~newer).sum()),
                     "injectedMaskApertureCells": int((newer & aperture).sum())}
            frozen = residual(injected[j], design, older)
            adaptive = residual(injected[j], design, newer)
            if original_fits[j] is None or frozen is None or adaptive is None:
                details.append({"state": "TRAINING_SUPPORT_INSUFFICIENT", **shape})
                continue
            denom = actual[j, aperture].sum()
            before = original_fits[j]
            frozen_ratio = float((frozen[aperture]-before[aperture]).sum()/denom)
            adaptive_ratio = float((adaptive[aperture]-before[aperture]).sum()/denom)
            details.append({"state": "MEASURED", "frozenOriginalMaskFluxRatio": frozen_ratio,
                            "adaptiveFluxRatio": adaptive_ratio,
                            "maskChangeContribution": adaptive_ratio-frozen_ratio, **shape})
        measurements[key] = {"state": "MEASURED", "perNight": details,
                             "unmaskedAffineRatios": control["fluxRatioByNight"],
                             "truthMaskRatios": earlier["affineTruthMask"].get("fluxRatioByNight")}
    return measurements

def run(field, visits):
    x, y, common, nights, _ = helpers_env["maps"](visits)
    xs, ys = x[common], y[common]
    recorded = baseline["fields"][field]
    if len(common) != recorded["commonCells"] or [v[0] for v in visits] != recorded["nightIds"]:
        raise ValueError("Night roster or support differs")
    design = helpers_env["plane_basis"](xs, ys)
    original = np.asarray([[np.median(n[i][1]) for i in common] for n in nights])
    masks = three_night_masks(original, design, xs, ys)
    crosscheck_mask_independence(original, design, xs, ys, masks)
    fits = [residual(level, design, mask) for level, mask in zip(original, masks, strict=True)]
    results = {}
    for key, case in recorded["cases"].items():
        width = int(key.split("/")[-1].removesuffix("px"))
        results[key] = evaluate_morphology(nights, common, design, xs, ys, case, width, original, masks, fits)
    return {"commonCells": len(common), "nightIds": recorded["nightIds"],
            "baselineMaskCellCounts": masks.sum(axis=1).tolist(), "cases": results,
            "heldNightPerturbationControlPassed": True}

fields = {}
helper = helpers_env["helpers"]
for field in helpers_env["protocol"]["fields"]:
    roster = {}
    for record in helpers_env["acquisition"]["inputs"]:
        if record["field"] == field:
            roles = roster.setdefault(record["referenceId"], {})
            if record["role"] in roles:
                raise ValueError("Duplicate observation file")
            roles[record["role"]] = record
    visits = helper["read_visits"](source, field, roster, helpers_env["fits"], helpers_env["WCS"], np)
    fields[field] = run(field, visits)
receipt = {"schema": "BKL046_ZTF_DIFFUSE_FILAMENT_LEAVE_NIGHT_CROSS_MASK_V1",
           "pins": {**baseline["pins"], "pixelInjectionDriver": DRIVER_PIN, "pixelInjectionReport": BASELINE_PIN},
           "policy": {"otherNightsRequired": 2, "otherNightsAvailable": 3,
                      "positiveSignificanceAbove": 2.0, "noiseScale": "1.4826 times median absolute deviation",
                      "dilationEdges": 1, "dilationConnectivity": 4, "minimumTrainingCells": 12},
           "maskUsesNoInjectedTruth": True, "usesNoHeldNightIntensitiesForMask": True, "usesCommonDqFromAllNights": True,
           "nativeExecutions": 0, "scientificClosures": 0, "fields": fields}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(receipt, sort_keys=True, indent=2, allow_nan=False) + "\n")
