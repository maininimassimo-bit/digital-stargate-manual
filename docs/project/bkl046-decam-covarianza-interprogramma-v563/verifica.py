from hashlib import sha256
import json
import math
from pathlib import Path

here = Path(__file__).parent
root = here.parent
base = root / "BKL046-DECam-S12-covarianza-nativa-v561"
matched = root / "BKL046-DECam-S12-covarianza-fondo-v562"
plan_bytes = (here / "protocollo.json").read_bytes()
plan = json.loads(plan_bytes)


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


name = base / "verifica.py"
code = read(name, plan["nativeCodeSha256"]).decode()
read(base / "protocollo.json", plan["nativePlanSha256"])
results = json.loads(read(matched / "riscontro.json", plan["matchedResultSha256"]))["visits"]
prefix, marker, _ = code.partition("\ncheck_autocorrelation()\n")
if not marker:
    raise ValueError("Missing native covariance driver boundary")
s = {"__file__": str(name)}
exec(compile(prefix, str(name), "exec"), s)
s["check_autocorrelation"]()
np = s["np"]
inputs, lag = s["s"], s["lag"]
selection = root / "BKL046-DECam-bordi-holdout-NOIRLab-v518/selezione.json"
pairs = json.loads(read(selection, plan["selectionSha256"]))["selected"]
groups = {p["proposal"]: {p["referenceVisit"], p["targetVisit"]} for p in pairs}
union = set().union(*groups.values())
if len(groups) != 3 or len(union) != 6 or union != set(results) or union != set(inputs["sources"]):
    raise ValueError("Frozen cohort differs")


def train(foreign):
    variants = {}
    for radius in s["plan"]["lagRadii"]:
        vectors = [np.asarray(results[v]["kernels"][str(radius)]) for v in foreign]
        kernel = np.mean(vectors, axis=0)
        if kernel.shape != (2*radius+1, 2*radius+1) or not np.isfinite(kernel).all():
            raise ValueError("Unexpected kernel")
        np.testing.assert_allclose(kernel, kernel[::-1, ::-1], atol=1e-12, rtol=0)
        variants[radius] = np.pad(kernel, lag-radius)
    return variants


rows = {}
for program, held in sorted(groups.items()):
    foreign = sorted(union - held)
    if len(foreign) != 4 or any(v in held for v in foreign):
        raise ValueError("Foreign training cohort differs")
    kernels = train(foreign)
    marginal = kernels[lag][lag, lag]
    for visit in sorted(held):
        frame, _ = s["load"](visit, inputs["sources"][visit], inputs["maps"][visit])
        predicted = s["held_metrics"](frame, kernels[lag], kernels)
        measures = {}
        for r, value in predicted.items():
            within = results[visit]["held"][str(r)]
            upstream = value["models"]["diagonalOfficial"]["dispersion"]
            if (value["count"] != within["count"]
                    or not math.isclose(upstream, within["models"]["diagonalOfficial"]["dispersion"], rel_tol=1e-12)):
                raise ValueError("Held control differs from v562")
            scalar = float(np.mean([results[v]["held"][str(r)]["apertureScalarControl"]["trainDispersion"]
                                    for v in foreign]))
            dispersion = upstream / scalar
            measures[r] = {
                "count": value["count"], "foreignKernelModels": value["models"],
                "foreignApertureScalarControl": {"trainDispersion": scalar, "dispersion": dispersion,
                                                 "withinTolerance": abs(dispersion-1) <= s["plan"]["tolerance"]},
                "withinVisitReference": {k: v for k, v in within["models"].items() if k.startswith("covariance")},
                "withinVisitApertureScalarControl": within["apertureScalarControl"],
            }
        rows[visit] = {"program": program, "trainingVisits": foreign, "foreignMarginalVariance": float(marginal),
                       "held": measures}
print(json.dumps({"schema": plan["schema"], "protocolSha256": sha256(plan_bytes).hexdigest(),
                  "v562HeldCohortVerified": True, "visits": rows,
                  "nativeStarted": False, "scientificClosure": False},
                 indent=2, sort_keys=True, allow_nan=False))
