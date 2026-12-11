"""Measure mask-induced residuals with donor-night-only diffuse injections."""
from hashlib import sha256
import json
from pathlib import Path
import sys

MASK_PIN = "a752a5529011ba4c84ac100fecc316bcdbdfab06ade54b1edc89edf3310c561e"
CYGNUS_ACQ = "b82a16eb63ffe56ed028daf4d89e2abbc4ce57aca15ebcdd32af037cb88ca665"
CYGNUS_RESULT = "c51bddaf9489059b5bb5e4fd68ed6b3ca7190359063e44b9090026a0168d981c"
MASK_RESULT = "a76113de2b4df22ddc01e21bb9f9b6ab43295c708b12ac54d7cf4d3b3b50d7de"

def read(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name}: pin differs")
    return value

source, previous, runtime, injection, mask, cygnus, output = map(Path, sys.argv[1:])
script = mask / "maschera.py"
text = read(script, MASK_PIN).decode("utf-8-sig")
prefix = text[:text.index("\nfields = {}")]
saved = sys.argv
env = {}
try:
    sys.argv = [str(script), *map(str, (source, previous, runtime, injection, output))]
    exec(compile(prefix, str(script), "exec"), env)
finally:
    sys.argv = saved

tools = env["helpers_env"]
np = env["np"]
maps = tools["maps"]
filament = tools["filament"]
prior_mask = json.loads(read(mask / "confronto.json", MASK_RESULT))
third = json.loads(read(cygnus / "riscontro.json", CYGNUS_RESULT))
third_acq = json.loads(read(cygnus / "acquisizione.json", CYGNUS_ACQ))

def measure(field, visits, baseline, previous_masks):
    x, y, common, nights, _ = maps(visits)
    xs, ys = x[common], y[common]
    recorded = baseline["cases"]
    if len(common) != baseline["commonCells"] or [v[0] for v in visits] != baseline["nightIds"]:
        raise ValueError("Changed support or night roster")
    design = tools["plane_basis"](xs, ys)
    original = np.asarray([[np.median(n[i][1]) for i in common] for n in nights])
    mask_for = env["three_night_masks"]
    starting = mask_for(original, design, xs, ys)
    if starting.sum(axis=1).tolist() != previous_masks["baselineMaskCellCounts"]:
        raise ValueError("Changed starting masks")
    residual = env["residual"]
    no_injection = [residual(level, design, fitmask) for level, fitmask in zip(original, starting, strict=True)]
    results = {}
    for key, case in recorded.items():
        width = int(key.split("/")[-1].removesuffix("px"))
        center = case["centerXY"]
        expected = filament(xs, ys, center, width)
        aperture = expected >= np.exp(-2.)
        far = expected < 1e-4
        if aperture.sum() != case["apertureCommonCells"]:
            raise ValueError("Changed stellar-mask geometry")
        cases = {}
        for amplitude in tools["AMPLITUDES"]:
            label = str(amplitude)
            earlier = previous_masks["cases"][key][label]
            if earlier["state"] != "MEASURED":
                cases[label] = {"state": earlier["state"]}
                continue
            injected = np.asarray([[np.median(raw + amplitude*filament(*xy, center, width))
                                    for xy, raw in (n[i] for i in common)] for n in nights])
            full_injection_masks = mask_for(injected, design, xs, ys)
            per_night = []
            for hold in range(len(nights)):
                donor_only = injected.copy()
                donor_only[hold] = original[hold]
                night_mask = mask_for(donor_only, design, xs, ys)[hold]
                if not np.array_equal(night_mask, full_injection_masks[hold]):
                    raise ValueError("Held night leaked into the mask")
                if night_mask.sum() != earlier["perNight"][hold]["injectedMaskCells"]:
                    raise ValueError("Changed donor masks")
                result = residual(original[hold], design, night_mask)
                if result is None or no_injection[hold] is None:
                    per_night.append({"state": "TRAINING_SUPPORT_INSUFFICIENT"})
                    continue
                effect = result - no_injection[hold]
                # Denominator is the counterfactual, measured median increment if the
                # same filament had been injected into the held night.
                benchmark = (injected[hold, aperture]-original[hold, aperture]).sum()
                if benchmark <= 0:
                    raise ValueError("Counterfactual response not positive")
                frozen = residual(donor_only[hold], design, starting[hold])
                np.testing.assert_array_equal(frozen, no_injection[hold])
                per_night.append({
                    "state": "MEASURED", "changedMaskCells": int((night_mask != starting[hold]).sum()),
                    "apertureCells": int(aperture.sum()), "farCells": int(far.sum()),
                    "apertureMeanSpuriousLevelDn": float(effect[aperture].mean()),
                    "apertureSpuriousFractionOfCounterfactualSignal": float(effect[aperture].sum()/benchmark),
                    "farCellP90AbsoluteSpuriousLevelDn": float(np.percentile(np.abs(effect[far]),90)) if far.any() else None,
                    "frozenMaskSpuriousLevelDn": 0.0,
                })
            cases[label] = {"state": "MEASURED", "perNight": per_night}
        results[key] = cases
    return {"field": field, "nightIds": baseline["nightIds"], "commonCells": len(common), "cases": results}

def load_field(root, field, acquisition):
    roster = {}
    for entry in acquisition["inputs"]:
        if entry["field"] == field:
            roles = roster.setdefault(entry["referenceId"], {})
            if entry["role"] in roles:
                raise ValueError("Duplicate observation file")
            roles[entry["role"]] = entry
    helper = tools["helpers"]
    return helper["read_visits"](root, field, roster, tools["fits"], tools["WCS"], np)

fields = {}
for field in tools["protocol"]["fields"]:
    visits = load_field(source, field, tools["acquisition"])
    fields[field] = measure(field, visits, env["baseline"]["fields"][field], prior_mask["fields"][field])
field = "Cygnus"
visits = load_field(cygnus, field, third_acq)
fields[field] = measure(field, visits, third["baselineInjections"], third["crossNightMasks"])
report = {"schema": "BKL046_ZTF_DIFFUSE_DONOR_ONLY_INJECTION_V1",
          "pins": {"maskDriver": MASK_PIN, "maskResult": MASK_RESULT, "cygnusAcquisition": CYGNUS_ACQ,
                   "cygnusResult": CYGNUS_RESULT, "pixelInjectionResult": env["BASELINE_PIN"]},
          "heldNightReceivesNoInjection": True, "supportDqFixedForAllComparisons": True,
          "counterfactualSameFilamentUsedOnlyForScaling": True,
          "spuriousResidualIsDifferenceBetweenBackgroundFits": True,
          "nativeExecutions": 0, "scientificClosures": 0, "fields": fields}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n")
