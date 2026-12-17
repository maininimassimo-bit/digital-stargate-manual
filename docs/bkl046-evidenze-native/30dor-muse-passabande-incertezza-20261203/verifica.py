"""Bound first-order conditional variance and test joint one-sigma perturbations."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

runtime, archive, decam, muse, hst, refits, folded, output = map(Path, sys.argv[1:])

def pinned(path, digest):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == digest
    return raw

src = archive / "verifica.py"
raw = pinned(src, "9445f943d93ac81a087a22e800be4c886b98bdb5b41c0a9070f8a64c6943601a")
fits = json.loads(pinned(refits, "bf79f40827bb2eab9b04dab0c3c0e52b8a37ebf69d945a87dd28fcfc0800c576"))
previous = json.loads(pinned(folded, "e205a1ab32f5b90584d8f68ff65da11389627557f5ae4dfb961a1da63183eb56"))
head, anchor, _ = raw.decode().partition("\nrows=[]\n")
assert anchor
s = {"__file__": str(src)}
old = sys.argv
try:
    sys.argv = [str(p) for p in (src, runtime, archive, decam, muse, hst, output)]
    exec(compile(head, str(src), "exec"), s)
finally:
    sys.argv = old

slots = [(line, value, sigma) for line in ("n6548", "ha", "n6583")
         for value, sigma in (("integratedFluxInCubeUnits", "conditionalFluxSigma"),
                              ("barycentricVelocityKmS", "conditionalVelocitySigmaKmS"))]

def evaluate(record, velocity):
    hf = s["line_factors"](s["hst_curve"], record, s["rest_vacuum"], velocity, 0)
    df = s["line_factors"](s["decam_curve"], record, s["rest_air"], 0, 0)
    return s["mixture"](record, df) / s["mixture"](record, hf) - 1

def perturb(original, offsets):
    altered = {name: dict(values) for name, values in original.items()}
    for (line, value, sigma), offset in zip(slots, offsets, strict=True):
        assert original[line][sigma] > 0
        altered[line][value] += offset * original[line][sigma]
        if value == "integratedFluxInCubeUnits":
            assert altered[line][value] > 0
    return altered

results = []
for i, old_result in enumerate(previous["results"]):
    windows = {}
    for patch in fits["rows"]:
        scenario = patch["scenarios"][i]
        assert scenario["window"] == old_result["measurementWindow"]
        windows[tuple(patch["pixel"])] = scenario["fits"]
    for row in old_result["measurements"]:
        record = windows[tuple(row["musePixel"])]
        velocity = row["geocentricProjectedVelocityKmS"]
        nominal = evaluate(record, velocity)
        assert nominal == row["decamToHstExtraAfterHaNormalization"]

        def first_order(eps):
            responses = []
            for index in range(len(slots)):
                offsets = [0.] * len(slots)
                offsets[index] = eps
                plus = evaluate(perturb(record, offsets), velocity)
                offsets[index] = -eps
                minus = evaluate(perturb(record, offsets), velocity)
                responses.append((plus-minus)/(2*eps))
            return responses

        slopes = first_order(.005)
        refined = first_order(.0025)
        step_sensitivity = max(abs(a-b) for a,b in zip(slopes, refined, strict=True))
        impacts = [abs(v) for v in refined]
        totals = [evaluate(perturb(record, signs), velocity)
                  for signs in product((-1,1), repeat=len(slots))]
        std_upper = sum(impacts)
        results.append(dict(pixel=row["musePixel"], hstId=row["hstId"],
                            noiseWindow=old_result["measurementWindow"], nominal=nominal,
                            diagonalStd=sum(v**2 for v in impacts)**.5,
                            arbitraryCorrelationStdUpper=std_upper,
                            arbitraryCorrelationStdLower=max(2*max(impacts)-std_upper,0),
                            derivativesPerMarginalSigma=refined,
                            derivativeStepSensitivity=step_sensitivity,
                            cornerMin=min(totals), cornerMax=max(totals)))
assert len(results) == 40
with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(dict(schema="BKL046_MUSE_BANDPASS_MARGINAL_SENSITIVITY_V1",
                   parameterOrder=[list(x) for x in slots], rows=results,
                   verifiedNominalExactly=True, marginalSigmaConditional=True,
                   arbitraryCorrelationBoundsFirstOrder=True, cornersAreConfidenceInterval=False,
                   bandpassAssumptionsFixed=True, nativeExecutions=0),
              stream, sort_keys=True, indent=2, allow_nan=False)
    stream.write("\n")
