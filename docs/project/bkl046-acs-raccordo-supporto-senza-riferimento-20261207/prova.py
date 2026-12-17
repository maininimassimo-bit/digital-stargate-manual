from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
from statistics import median
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

PARENTS = {
    "NGC104": ("BKL046-NGC104-Ricomposizione-Reale-20261207",
               "0345c7fc244dcded196f989caef615dad1bc8c581f5ef61142ae0da21916479d"),
    "NGC288": ("BKL046-NGC288-Ricomposizione-Reale-20261207",
               "56131bf17a01ddcd989a7a39426bd0b96a2b37a385503d2abcf42d7c78662d77"),
}
CAP = 2.


def prep(long, short, sky, np):
    return [np.where(p["good"], p["pixels"] - np.median(p["pixels"][sky]), np.nan)
            for p in (long, short)]


def decide(long, donor, trail, aperture, distance, wing, plan, y, x, np, ring, align):
    sky = ring & long["good"] & donor["good"]
    if sky.sum() < plan["minimumSkyPixels"]:
        return dict(status="DONOR_SKY_INSUFFICIENT"), None
    original, short = prep(long, donor, sky, np)
    fit = align(original, short, wing, plan, y, x, np)
    if fit is None:
        return dict(status="DONOR_ALIGNMENT_UNAVAILABLE"), None
    aligned = fit.pop("values")
    long_valid = (long["good"] | trail) & long["valid"]
    long_rate = np.where(long_valid, long["pixels"] - np.median(long["pixels"][sky]), np.nan)
    valid = aperture & np.isfinite(long_rate) & np.isfinite(aligned)
    decision = dict(support=int(valid.sum()), skyPixels=int(sky.sum()), donorAlignment=fit)
    if valid.sum() < plan["minApertureSupport"] * aperture.sum() or not np.all(valid[trail]):
        return dict(decision, status="DONOR_SUPPORT_INSUFFICIENT"), None
    direct = float(long_rate[valid].sum())
    if not direct > 0:
        return dict(decision, status="NONPOSITIVE_DIRECT"), None
    possible = {"direct": long_rate}
    differences = {}
    for width in (0, 2, 3):
        weight = trail.astype(float) if width == 0 else .5 * (1 + np.cos(np.pi * np.minimum(distance / width, 1.)))
        composite = np.where(weight > 0, (1 - weight)*long_rate + weight*aligned, long_rate)
        delta = float(100 * (composite[valid].sum() / direct - 1))
        differences[str(width)] = delta
        if abs(delta) <= CAP:
            possible[str(width)] = composite
    selected = next(reversed(possible))
    return dict(decision, status="SELECTED", choice=selected, apertureChangesPct=differences), (
        valid, long_rate, possible[selected])


def check_reference(reference, long, decision, frozen, trail, aperture, wing, plan, y, x, np, ring, align):
    if frozen is None:
        return {"decision": decision, "validation": "NO_DECISION", "status": "NO_DECISION"}
    valid, direct, composite = frozen
    sky = ring & long["good"] & reference["good"]
    if sky.sum() < plan["minimumSkyPixels"]:
        return dict(decision=decision, validation="REFERENCE_SKY_INSUFFICIENT", status="REFERENCE_UNAVAILABLE")
    original, short = prep(long, reference, sky, np)
    fit = align(original, short, wing, plan, y, x, np)
    if fit is None:
        return dict(decision=decision, validation="REFERENCE_ALIGNMENT_UNAVAILABLE", status="REFERENCE_UNAVAILABLE")
    expected = fit.pop("values")
    verify = valid & np.isfinite(expected)
    details = dict(decision=decision, validationPixels=int(verify.sum()), referenceAlignment=fit)
    if verify.sum() < plan["minApertureSupport"] * aperture.sum() or not np.all(verify[trail]):
        return dict(details, validation="REFERENCE_SUPPORT_INSUFFICIENT", status="REFERENCE_UNAVAILABLE")
    truth = float(expected[verify].sum())
    if not truth > 0:
        return dict(details, validation="REFERENCE_NONPOSITIVE", status="REFERENCE_UNAVAILABLE")
    pairs = ((np.s_[1:, :], np.s_[:-1, :]), (np.s_[:, 1:], np.s_[:, :-1]))
    links = [(a, b, (trail[a] != trail[b]) & verify[a] & verify[b]) for a, b in pairs]

    def metrics(pixels):
        residual = pixels - expected
        gradients = np.concatenate([(residual[a] - residual[b])[take] for a, b, take in links])
        if not gradients.size:
            raise ValueError("No edges on retained boundary")
        return dict(errorPct=float(100 * (pixels[verify].sum() / truth - 1)),
                    gradientRms=float(np.sqrt(np.mean(gradients**2))))

    return dict(details, status="MEASURED", validation="MEASURED",
                direct=metrics(direct), selected=metrics(composite))


def replacement(align):
    def evaluate(long, donor, reference, trail, plan, y, x, np, ring):
        radius = np.hypot(y, x)
        aperture = radius <= plan["apertureRadiusPx"]
        ry, rx = np.nonzero(trail)
        half = (trail.shape[0] - 1) // 2
        distance = np.min(np.hypot(y[..., None] - (ry - half), x[..., None] - (rx - half)), axis=2)
        wing = long["good"] & (radius >= plan["wingAnnulusPx"][0]) & (radius <= plan["wingAnnulusPx"][1]) & (
            distance > plan["wingMinimumDistanceToTrailPx"])
        decision, frozen = decide(long, donor, trail, aperture, distance, wing, plan, y, x, np, ring, align)
        return check_reference(reference, long, decision, frozen, trail, aperture, wing, plan, y, x, np, ring, align)
    return evaluate


def pinned(path, digest):
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected digest for {path.name}")


def run(field, base, temporary, fits, np):
    leaf, digest = PARENTS[field]
    path = base / leaf / "misura.py"
    pinned(path, digest)
    entry = runpy.run_path(str(path))["main"]
    namespace = entry.__globals__
    if field == "NGC104":
        namespace["evaluate"] = replacement(namespace["choose_shift"])
    else:
        def run_with_alternative(script):
            result = runpy.run_path(script)
            if Path(script) == base / PARENTS["NGC104"][0] / "misura.py":
                pinned(Path(script), PARENTS["NGC104"][1])
                result["evaluate"] = replacement(result["choose_shift"])
            return result
        namespace["runpy"] = SimpleNamespace(run_path=run_with_alternative)
        # Its legacy summary expects fixed-width variants from the old evaluator.
        namespace["summarize"] = lambda records, np: {}
    output = temporary / (field + ".json")
    entry(output, fits, np)
    return json.loads(output.read_bytes())


def metrics(rows):
    observed = [r for r in rows if r.get("validation") == "MEASURED"]
    choices = [(r, r["decision"]) for r in rows if "decision" in r]
    return dict(
        decisions=dict(Counter(d["status"] for _, d in choices)),
        validated=dict(Counter(r["validation"] for r, _ in choices)),
        choices=dict(Counter(d["choice"] for _, d in choices if d["status"] == "SELECTED")),
        unvalidatedSelections=sum(d["status"] == "SELECTED" and r["validation"] != "MEASURED" for r, d in choices),
        result={mode: dict(medianAbsoluteFluxErrorPct=median(abs(r[mode]["errorPct"]) for r in observed),
                           withinFivePct=sum(abs(r[mode]["errorPct"]) <= 5 for r in observed),
                           medianBoundaryRms=median(r[mode]["gradientRms"] for r in observed))
                for mode in ("direct", "selected")} if observed else {})


def main(base):
    sys.path.insert(0, str(base / "BKL046-ACS-WFC-runtime-7.2.0"))
    from astropy.io import fits
    import numpy as np
    with TemporaryDirectory() as temp:
        raw = {field: run(field, base, Path(temp), fits, np) for field in PARENTS}
    first = raw["NGC104"]["records"]
    second = raw["NGC288"]["cases"]
    if len(second) != 64 or sum(r["status"] == "PREVIOUS_SUPPORT_SCREEN_FAILED" for r in second) != 23:
        raise ValueError("Saturation denominator changed")
    expanded = {"NGC104": first, "NGC288": [t for r in second for t in r.get("trials", ())]}
    if len(expanded["NGC288"]) != 164:
        raise ValueError("NGC288 trial roster changed")
    return dict(schema="BKL046_ACS_RECOMPOSITION_DONOR_ONLY_SUPPORT_V1", capPct=CAP,
                summaries={field: metrics(rows) for field, rows in expanded.items()},
                parentPins=PARENTS, raw=raw, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), indent=2, sort_keys=True, allow_nan=False))