import hashlib
import itertools
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).parent

def read(path, pin=None):
    raw = path.read_bytes()
    if pin and hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError(f"Hash mismatch: {path}")
    return json.loads(raw.decode("utf-8-sig"))

def flux(m, method):
    large = m["largeFluxDetectorUnits"]
    if method == "r3":
        return large * m["growth"]
    if method == "r5":
        return large
    if method == "r5_alternate_background":
        return large * (1 + m["largeFluxFractionalShift"])
    raise ValueError(method)

def score(rows, first, second, method):
    pairs = [(r["sourceId"], flux(ms[first], method), flux(ms[second], method)) for r, ms in rows]
    if not all(math.isfinite(a) and math.isfinite(b) and a > 0 and b > 0 for _, a, b in pairs):
        raise ValueError("Nonpositive or nonfinite flux")
    delta = [-2.5 * math.log10(b / a) for _, a, b in pairs]
    residuals = [x - statistics.median(delta[:i] + delta[i+1:]) for i, x in enumerate(delta)]
    absolute = sorted(map(abs, residuals))
    return {
        "signedMedianRawMag": statistics.median(delta),
        "medianAbsoluteResidualMag": statistics.median(absolute),
        "p90AbsoluteResidualMag": absolute[math.ceil(0.90 * len(absolute)) - 1],
        "residualsMag": dict(zip((sid for sid, _, _ in pairs), residuals, strict=True))
    }

def main(output):
    plan = read(ROOT / "protocollo.json", "993bbfd53d81c1247d047c91f1ad648e2e576419154bc1c8a04563b63fd40959")
    ap = read(Path("O:/BKL046-DECam-aperture-pilota-v1/riscontro.json"), plan["apertureSha256"])
    gaia = read(Path("O:/BKL046-DECam-Gaia-astrometria-v1/riscontro.json"), plan["gaiaSha256"])
    fields = []
    for field, associated in zip(ap["fields"], gaia["fields"], strict=True):
        if field["field"] != associated["field"]:
            raise ValueError("Field mismatch")
        index = {(tuple(r["referencePixel"]), tuple(r["worldDeg"])): r["measurements"] for r in field["measurements"]}
        rows = [(r, index[(tuple(r["referencePixel"]), tuple(r["worldDeg"]))]) for r in associated["matches"] if r.get("strictSubset") is True]
        ids = {r["sourceId"] for r, _ in rows}
        if len(index) != len(field["measurements"]) or len(ids) != len(rows) or len(rows) != associated["strictSubset"] or len(rows) < 3 or any(len(ms) != 3 for _, ms in rows):
            raise ValueError("Frozen cohort incomplete or duplicated")
        visits = field["visits"]
        results = []
        for i, j in plan["pairs"]:
            results.append({
                "visits": [visits[i]["visit"], visits[j]["visit"]],
                "detectors": [visits[i]["detector"], visits[j]["detector"]],
                "methods": {method: score(rows, i, j, method) for method in plan["methods"]}
            })
        fields.append({"field": field["field"], "sources": len(rows), "pairs": results})
    report = {
        "schema": plan["schema"], "protocolSha256": hashlib.sha256((ROOT / "protocollo.json").read_bytes()).hexdigest(),
        "fields": fields, "absoluteCalibration": False, "scientificClosures": 0
    }
    with Path(output).open("x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n")

if __name__ == "__main__":
    main(sys.argv[1])
