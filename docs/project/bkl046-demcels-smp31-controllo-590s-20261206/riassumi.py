"""Summarize masked recovery on one unsaturated independent 590.7 s exposure."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


def describe(vals):
    if not vals:
        return {"eligible": 0}
    return {"eligible": len(vals), "medianSigned": median(vals), "medianAbsolute": median(map(abs, vals)),
            "within5pct": sum(abs(x) <= .05 for x in vals), "signedRange": [min(vals), max(vals)]}


def main(src, dst):
    data = src.read_bytes()
    result = json.loads(data)
    cases = result["cases"]
    out = {"sourceSha256": sha256(data).hexdigest(),
           "commonFwhmArcsec": result["commonFwhmArcsec"], "distinctObservedControls": 1,
           "targetExposureSeconds": result["targetExposureSeconds"],
           "caseCount": len(cases), "sharedExposureAcrossCases": True, "scientificClosure": False, "groups": []}
    for domain in ["native", "commonPSF"]:
        for radius in (1.5, 2.5, 3.5):
            rows = [r for case in cases if case["domain"] == domain
                    for r in case["measurements"] if r["radiusArcsec"] == radius]
            accepted = [r for r in rows if "models" in r and
                        all("fractionalError" in r["models"][m] for m in ["base", "shiftedWide"])]
            out["groups"].append({
                "domain": domain, "radiusArcsec": radius, "scheduled": len(rows),
                "commonEligible": len(accepted),
                "visibleOnly": describe([r["visibleOnlyFractionalError"] for r in accepted]),
                **{name: describe([r["models"][name]["fractionalError"] for r in accepted])
                   for name in ["base", "shiftedWide"]},
            })
    with dst.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))