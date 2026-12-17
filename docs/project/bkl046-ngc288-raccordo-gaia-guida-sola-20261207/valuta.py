from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
import warnings

CODE_SHA = "cd3608a159df8cf05406046437c0a801735b81c3100c1688e92a3d024acF7e0d".lower()
CAP = 2.


def decision(long, donor, moved, trail, aperture, plan, method, ring, y, x, np):
    a, b = long["stamp"], donor["stamp"]
    sky = ring & a["good"] & b["good"]
    if sky.sum() < plan["minimumSkyPixels"]:
        return dict(status="DONOR_SKY_INSUFFICIENT"), None
    direct = np.where((a["good"] | trail) & a["valid"], a["pixels"] - np.median(a["pixels"][sky]), np.nan)
    donor_rate = np.where(b["good"], b["pixels"] - np.median(b["pixels"][sky]), np.nan)
    px, py = moved
    aligned = method["shifted"](donor_rate, py-y, px-x, y, x, np)
    valid = aperture & np.isfinite(direct) & np.isfinite(aligned)
    details = dict(support=int(valid.sum()), skyPixels=int(sky.sum()))
    if valid.sum() < plan["minApertureSupport"] * aperture.sum() or not np.all(valid[trail]):
        return dict(details, status="DONOR_SUPPORT_INSUFFICIENT"), None
    original = float(direct[valid].sum())
    if not original > 0:
        return dict(details, status="NONPOSITIVE_DIRECT"), None
    sy, sx = np.nonzero(trail)
    distance = np.min(np.hypot(y[..., None] - (sy - 30), x[..., None] - (sx - 30)), axis=2)
    composites = {"direct": direct}
    changes = {}
    selected = "direct"
    for width in (0, 2, 3):
        weight = trail.astype(float) if width == 0 else .5 * (1 + np.cos(np.pi * np.minimum(distance / width, 1.)))
        composite = np.where(weight > 0, (1-weight) * direct + weight * aligned, direct)
        name = str(width)
        composites[name] = composite
        changes[name] = float(100 * (composite[valid].sum() / original - 1))
        if abs(changes[name]) <= CAP:
            selected = name
    return dict(details, status="SELECTED", choice=selected, changesPct=changes), (
        valid, direct, composites["3"], composites[selected])


def evaluate(long,donor,ref,geometry,trail,plan,method,ring,y,x,np):
    radius = np.hypot(y, x)
    circle = radius <= plan["apertureRadiusPx"]
    chosen, operational = decision(long, donor, geometry[0], trail, circle, plan, method, ring, y, x, np)
    if operational is None:
        return dict(decision=chosen, status="NO_DECISION")
    valid, direct, fixed, selected = operational
    a, truth = long["stamp"], ref["stamp"]
    sky = ring & a["good"] & truth["good"]
    if sky.sum() < plan["minimumSkyPixels"]:
        return dict(decision=chosen, status="REFERENCE_SKY_INSUFFICIENT")
    ref_rate = np.where(truth["good"], truth["pixels"] - np.median(truth["pixels"][sky]), np.nan)
    xp, yp = geometry[1]
    expected = method["shifted"](ref_rate, yp-y, xp-x, y, x, np)
    visible = valid & np.isfinite(expected)
    details = dict(decision=chosen, validationPixels=int(visible.sum()))
    if visible.sum() < plan["minApertureSupport"] * circle.sum() or not np.all(visible[trail]):
        return dict(details, status="REFERENCE_SUPPORT_INSUFFICIENT")
    flux = float(expected[visible].sum())
    if not flux > 0:
        return dict(details, status="REFERENCE_NONPOSITIVE")
    pairs = ((np.s_[1:, :], np.s_[:-1, :]), (np.s_[:, 1:], np.s_[:, :-1]))
    links = [(a, b, (trail[a] != trail[b]) & visible[a] & visible[b]) for a, b in pairs]
    metrics = {}
    # Use the result keys expected by the pinned replay.
    for key, values in (("direct", direct), ("gaia", fixed), ("wing", selected)):
        residual = values - expected
        gradients = np.concatenate([(residual[a] - residual[b])[take] for a, b, take in links])
        if not gradients.size:
            raise ValueError("No edges on retained boundary")
        metrics[key] = dict(errorPct=float(100 * (values[visible].sum() / flux - 1)),
                            boundaryRmsElectronsPerSecond=float(np.sqrt(np.mean(gradients**2))))
    return dict(details, status="MEASURED", comparison=metrics)


def main(base):
    sys.path.insert(0, str(base / "BKL046-ACS-WFC-runtime-7.2.0"))
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning, WCS
    import numpy as np

    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    code = base / "BKL046-NGC288-Ricomposizione-WCS-Qualificata-20261207" / "misura.py"
    if hashlib.sha256(code.read_bytes()).hexdigest() != CODE_SHA:
        raise ValueError("Qualified long/short registration source changed")
    runner = runpy.run_path(str(code))["main"]
    runner.__globals__["evaluate"] = evaluate
    with TemporaryDirectory() as temp:
        output = Path(temp) / "raw.json"
        runner(output, fits, WCS, np)
        report = json.loads(output.read_bytes())
    if report["parentCaseStatuses"] != {"EVALUATED": 41, "PREVIOUS_SUPPORT_SCREEN_FAILED": 23}:
        raise ValueError("Changed prior selection")
    trials = [t for row in report["records"] for t in row.get("trials", ())]
    if len(trials) != 164:
        raise ValueError("Unexpected configuration count")
    chosen = [t for t in trials if t["decision"]["status"] == "SELECTED"]
    measured = [t for t in trials if t["status"] == "MEASURED"]
    names = {"direct": "direct", "gaia": "fixedThree", "wing": "selected"}
    for trial in measured:
        trial["comparison"] = {names[key]: val for key, val in trial["comparison"].items()}
    report["summary"] = {names[key]: val for key, val in report["summary"].items()}
    report.update(schema="BKL046_NGC288_GAIA_DONOR_ONLY_RECOMPOSITION_V1", capPct=CAP,
                  qualifiedCodeSha256=CODE_SHA, decisionCount=len(chosen),
                  decisionChoices=dict(Counter(t["decision"]["choice"] for t in chosen)),
                  validatedChoices=dict(Counter(t["decision"]["choice"] for t in measured)),
                  unvalidatedChoices=len(chosen)-len(measured))
    return report


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), indent=2, sort_keys=True, allow_nan=False))