"""Evaluate a held-image-only robust affine background on three frozen ZTF cohorts."""
from hashlib import sha256
import json
from pathlib import Path
import sys

DONOR_PIN = "95d4f419803cda851d282797ba47348d9d07fabfe3f54bb38990702db186d08b"
DONOR_REPORT = "8b42ccd64e5bb77439f55da515309a161c75c8c3f71b9112d75eb17f3cdb1e97"
HUBER_C = 1.345
MAX_ITER = 200
TOLERANCE = 1e-10

def read(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name}: pin differs")
    return value

source, previous, runtime, injection, mask, cygnus, donor, output = map(Path, sys.argv[1:])
script = donor / "controllo-nullo.py"
text = read(script, DONOR_PIN).decode("utf-8-sig")
prior_donor = json.loads(read(donor / "riscontro.json", DONOR_REPORT))
helpers = {}
code = text[:text.index("def measure(")] + text[text.index("def load_field("):text.index("\nfields = {}")]
saved = sys.argv
try:
    sys.argv = [str(script), *map(str, (source, previous, runtime, injection, mask, cygnus, output))]
    exec(compile(code, str(script), "exec"), helpers)
finally:
    sys.argv = saved

tools = helpers["tools"]
np = helpers["np"]
maps = helpers["maps"]
filament = helpers["filament"]
load_field = helpers["load_field"]
prior_mask = helpers["prior_mask"]
third = helpers["third"]
initial = helpers["env"]["baseline"]

def robust(levels, basis):
    ordinary = np.linalg.lstsq(basis, levels, rcond=None)[0]
    residual = levels-basis@ordinary
    initial_center = np.median(residual)
    scale = 1.4826*np.median(np.abs(residual-initial_center))
    if not np.isfinite(scale) or scale <= 0:
        return None
    # Fixed scale within this fit; the original and injected image each estimate it.
    weights = np.ones(len(levels))
    current = ordinary
    for count in range(1, MAX_ITER+1):
        err = np.abs(levels-basis@current)
        clipped = err > HUBER_C*scale
        weights[clipped] = HUBER_C*scale/err[clipped]
        weights[~clipped] = 1.
        root = np.sqrt(weights)
        next_fit = np.linalg.lstsq(basis*root[:, None], levels*root, rcond=None)[0]
        if np.max(np.abs(next_fit-current)) <= TOLERANCE*max(1., scale):
            return levels-basis@next_fit, {"iterations": count, "scaleDn": float(scale),
                                           "clippedCells": int(clipped.sum())}
        current = next_fit
    return None

def self_test():
    x, y = np.meshgrid(np.linspace(-.5, .5, 9), np.linspace(-.5, .5, 7))
    design = np.column_stack((np.ones(x.size), x.ravel(), y.ravel()))
    signal = np.sin(np.arange(x.size))*0.25
    signal[0] += 15.
    first, _ = robust(signal, design)
    second, _ = robust(signal + design@np.array([3., 9., -2.]), design)
    np.testing.assert_allclose(first, second, rtol=0, atol=1e-10)
    if abs(first[0]) <= 14:
        raise ValueError("Outlier absorption control failed")

def response(field, visits, baseline, adaptive):
    x, y, common, nights, _ = maps(visits)
    xs, ys = x[common], y[common]
    recorded = baseline["cases"]
    if len(common) != baseline["commonCells"] or [v[0] for v in visits] != baseline["nightIds"]:
        raise ValueError("Changed support or night roster")
    basis = tools["plane_basis"](xs, ys)
    original = np.asarray([[np.median(n[i][1]) for i in common] for n in nights])
    plain = [robust(row, basis) for row in original]
    cases = {}
    for key, case in recorded.items():
        width = int(key.split("/")[-1].removesuffix("px"))
        center = case["centerXY"]
        expected = filament(xs, ys, center, width)
        aperture = expected >= np.exp(-2.)
        far = expected < 1e-4
        if aperture.sum() != case["apertureCommonCells"]:
            raise ValueError("Changed aperture")
        amplitude_cases = {}
        for amplitude in tools["AMPLITUDES"]:
            label = str(amplitude)
            earlier = case["amplitudes"][label]
            if earlier["state"] != "MEASURED":
                amplitude_cases[label] = {"state": earlier["state"]}
                continue
            injected = np.asarray([[np.median(raw + amplitude*filament(*xy, center, width))
                                    for xy, raw in (n[i] for i in common)] for n in nights])
            donor_case = prior_donor["fields"][field]["cases"][key][label]
            adaptive_case = adaptive["cases"][key][label]
            details = []
            for j in range(len(nights)):
                ref = (injected[j, aperture]-original[j, aperture]).sum()
                if ref <= 0:
                    raise ValueError("Counterfactual response not positive")
                fitted = robust(injected[j], basis)
                if plain[j] is None or fitted is None:
                    details.append({"state": "ROBUST_FIT_UNAVAILABLE"})
                    continue
                residual, diagnostics = fitted
                change = residual-plain[j][0]
                donors_only = injected.copy()
                donors_only[j] = original[j]
                held_fit = robust(donors_only[j], basis)
                np.testing.assert_array_equal(held_fit[0], plain[j][0])
                details.append({"state": "MEASURED", "huberFluxRatio": float(change[aperture].sum()/ref),
                                "plainAffineFluxRatio": earlier["affineAllCells"]["fluxRatioByNight"][j],
                                "crossNightMaskFluxRatio": adaptive_case["perNight"][j].get("adaptiveFluxRatio"),
                                "crossNightMaskDonorOnlyFraction": donor_case["perNight"][j].get(
                                    "apertureSpuriousFractionOfCounterfactualSignal"),
                                "huberDonorOnlyFraction": 0.0, "huberFit": diagnostics,
                                "farCellP90AbsoluteResidualChangeDn": float(np.percentile(np.abs(change[far]),90))
                                    if far.any() else None})
            amplitude_cases[label] = {"state": "MEASURED", "perNight": details}
        cases[key] = amplitude_cases
    return {"field": field, "nightIds": baseline["nightIds"], "commonCells": len(common), "cases": cases}

self_test()
fields = {}
for field in tools["protocol"]["fields"]:
    visits = load_field(source, field, tools["acquisition"])
    fields[field] = response(field, visits, initial["fields"][field], prior_mask["fields"][field])
field = "Cygnus"
visits = load_field(cygnus, field, helpers["third_acq"])
fields[field] = response(field, visits, third["baselineInjections"], third["crossNightMasks"])
report = {"schema": "BKL046_ZTF_DIFFUSE_SINGLE_NIGHT_HUBER_AFFINE_V1",
          "pins": {"donorDriver": DONOR_PIN, "donorReport": DONOR_REPORT,
                   "pixelInjectionResult": helpers["env"]["BASELINE_PIN"],
                   "crossNightMaskReport": helpers["MASK_RESULT"], "cygnusReport": helpers["CYGNUS_RESULT"]},
          "settings": {"huberThresholdScaleMultiple": HUBER_C, "maxIterations": MAX_ITER,
                       "absoluteCoefficientToleranceScaleMultiple": TOLERANCE},
          "holdsOriginalDqAndAperturesFixed": True, "usesNoOtherNightIntensities": True,
          "affineEquivarianceAndOutlierControlPassed": True,
          "nativeExecutions": 0, "scientificClosures": 0, "fields": fields}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n")
