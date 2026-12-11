"""Measure how M20 differential signal retention changes with signal amplitude."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def verified(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


root = Path(__file__).parent
authority = "28e3821a78bbdf1cab84eeef5805fd631ad03f3acde74391ca2b44c760060588"
plan = json.loads(verified(root / "protocollo.json", authority))
archive, transfer, cygnus, wide, masks, prediction, joint, robust, runtime, output = map(Path, sys.argv[1:])
driver = robust / "misura.py"
source = verified(driver, plan["baselineEngineSha256"]).decode("utf-8")
baseline = json.loads(verified(robust / "riscontro.json", plan["baselineReportSha256"]))
ns = {"__file__": str(driver)}
original_argv = sys.argv
try:
    sys.argv = [str(driver), *map(str, (archive, transfer, cygnus, wide, masks, prediction, joint, runtime, output))]
    exec(compile(source[:source.index("\nwith output.open(")], str(driver), "exec"), ns)
finally:
    sys.argv = original_argv

if ns["report"] != baseline:
    raise ValueError("Frozen robust model did not reproduce")
np, pred, env = ns["np"], ns["pred"], ns["env"]
visit, original, contrast = ns["visit"], ns["original"], ns["contrast"]
if pred["settings"]["peakDN"] != 4:
    raise ValueError("Unexpected baseline reference amplitude")


def arm(multiplier):
    observed, _ = ns["correction"](contrast, multiplier)
    p90 = np.array([pred["loss"](r) for r in contrast - ns["incidence"] @ observed])
    p90_ratio = float((p90 / ns["base_p90"]).max())
    series = []
    for peak in plan["peakDn"]:
        records = []
        for label, center in pred["injections"].items():
            aperture = pred["ellipse"](*env["centres"].T, center) <= 4
            profile = [peak * np.exp(-0.5 * pred["ellipse"](r["x"], r["y"], center)) for r in env["regions"]]
            for host in (-1, 0, 1, 2, 3):
                weights = np.ones(4) if host < 0 else np.eye(4)[host]
                injected = [values + weights[:, None] * injection for values, injection in zip(original, profile, strict=True)]
                data, edges = env["measure"](injected)
                corrected, _ = ns["correction"](edges, multiplier)
                before = (data - visit)[:, aperture].sum(axis=1)
                after = ((data - corrected) - (visit - observed))[:, aperture].sum(axis=1)
                np.testing.assert_allclose(before.sum(), after.sum(), rtol=0, atol=1e-9)
                if host < 0:
                    np.testing.assert_allclose(after, before, rtol=0, atol=1e-9)
                    np.testing.assert_allclose(edges, contrast, rtol=0, atol=1e-9)
                    continue
                if before[host] <= 0:
                    raise ValueError("Injection flux must be positive")
                response = after / before[host]
                if not np.isfinite(response).all():
                    raise ValueError("Injection response must be finite")
                retained = float(response[host])
                leakage = float(np.max(np.abs(np.delete(response, host))))
                records.append({"position": label, "visitIndex": host, "retention": retained,
                                "leakage": leakage, "passes": retained >= 0.9 and leakage <= 0.05})
        series.append({"peakDn": peak, "minimumRetention": min(r["retention"] for r in records),
                       "maximumLeakage": max(r["leakage"] for r in records), "passingInjections": sum(r["passes"] for r in records),
                       "allThresholdsMet": p90_ratio <= 1.1 and all(r["passes"] for r in records), "injections": records})
    return {"huberScaleMultiplier": multiplier, "maximumP90Ratio": p90_ratio, "amplitudeResponse": series}


arms = [arm(value) for value in (None, *plan["huberScaleMultipliers"])]
for current in arms[:2]:
    prior = next(value for value in baseline["arms"] if value["huberThresholdTrainingScale"] == current["huberScaleMultiplier"])
    row = next(value for value in current["amplitudeResponse"] if value["peakDn"] == 4)
    for check, reference in zip(row["injections"], prior["singleVisitChecks"], strict=True):
        if (check["position"], check["visitIndex"]) != (reference["position"], reference["injectedVisit"]):
            raise ValueError("Baseline injection order differs")
        np.testing.assert_allclose([check["retention"], check["leakage"]],
                                   [reference["retention"], reference["leakageMaximum"]], rtol=0, atol=1e-12)

report = {"schema": plan["schema"], "protocolSha256": authority, "baselineRobustReplayExact": True,
          "fixedAmplitudeCasesPerArm": 32, "sharedInjectionControlsPerArm": 8, "arms": arms,
          "independentValidation": False, "nativeExecutions": 0, "scientificClosures": 0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n")
