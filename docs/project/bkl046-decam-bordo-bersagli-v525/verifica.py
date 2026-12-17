import hashlib
import io
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path

here = Path(__file__).parent
config = (here / "protocollo.json").read_bytes()
settings = json.loads(config)
prior = here.parent / "BKL046-DECam-S12-raw-instcal-v523"


def read_pinned(name, pin):
    content = (prior / name).read_bytes()
    if hashlib.sha256(content).hexdigest() != settings[pin]:
        raise ValueError(f"Pin difforme: {name}")
    return content


code = read_pinned("verifica.py", "sourceCodeSha256").decode()
previous = json.loads(read_pinned("riscontro.json", "sourceResultSha256"))
if hashlib.sha256((here / "acquisizione.json").read_bytes()).hexdigest() != settings["sourceAcquisitionSha256"]:
    raise ValueError("Ricevuta bersagli difforme")
if not previous["geometryQualifiedForTheseThreePairs"] or any(
        item["geometry"] != settings["expectedGeometry"] for item in previous["results"]):
    raise ValueError("Geometria pregressa difforme")

start, end = "    quadrants = []", '    results.append({"visit": r["visit"], "proposal": r["proposal"], "rawDetsec"'
overlay = """
    quadrants = []
    full = []
    margin = 96
    for side, (low, high) in itertools.product(("x-low", "x-high", "y-low", "y-high"),
                                                edge_settings["bandsAlongArrayNormals"]):
        normal = np.arange(low, high)
        x_side = side.startswith("x")
        if side.endswith("high"):
            dimension = width if x_side else height
            normal = dimension - 1 - normal
        side_dim = height if x_side else width
        tangent = np.arange(margin, side_dim - margin, 1)
        ys, xs = np.meshgrid(*( (tangent, normal) if x_side else (normal, tangent)), indexing="ij")
        ys, xs = ys.ravel(), xs.ravel()
        valid = np.isfinite(s_lap[ys, xs])
        for dy, dx in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            valid &= quality[ys + dy, xs + dx] == 0
        ys, xs = ys[valid], xs[valid]
        features = s_lap[ys, xs]
        strong = np.abs(features) >= np.quantile(np.abs(features), .90) if len(features) else np.array([], dtype=bool)
        cell = {"side": side, "band": [low, high], "points": int(strong.sum())}
        if cell["points"] < edge_settings["minPoints"]:
            quadrants.append({**cell, "status": "INSUFFICIENT_SUPPORT", "passes": False})
            continue
        ys, xs, profile = ys[strong], xs[strong], normalize(features[strong])
        candidates = []
        for fy, fx in itertools.product((False, True), repeat=2):
            oriented = raw_lap[::-1 if fy else 1, ::-1 if fx else 1]
            for dy, dx in itertools.product(range(3), repeat=2):
                score = float(profile @ normalize(oriented[ys + dy, xs + dx]))
                candidates.append({"dy": dy, "dx": dx, "flipY": fy, "flipX": fx, "score": score})
        candidates.sort(key=lambda c: -c["score"])
        best, second = candidates[:2]
        shifted = raw_lap[::-1 if best["flipY"] else 1, ::-1 if best["flipX"] else 1]
        null = float(profile @ normalize(shifted[ys + best["dy"] + (32 if x_side else 0),
                                                  xs + best["dx"] + (0 if x_side else 32)]))
        geometry = {key: best[key] for key in ("dx", "dy", "flipX", "flipY")}
        passed = (best["score"] >= edge_settings["minScore"]
                  and best["score"] - max(second["score"], null) >= edge_settings["minMargin"]
                  and geometry == edge_settings["expectedGeometry"])
        full.append(geometry)
        quadrants.append({**cell, "winner": best, "runnerUp": second, "displacedScore": null,
                          "status": "MEASURED", "passes": passed})
    agree = len(full) == len(quadrants) and all(q["passes"] for q in quadrants)
"""
if code.count(start) != 1 or code.count(end) != 1:
    raise ValueError("Punto di osservazione ambiguo")
adapted = code[:code.index(start)] + overlay + code[code.index(end):]
out = io.StringIO()
argv = sys.argv
try:
    sys.argv = [str(here / "verifica.py"), settings["sourceAcquisitionSha256"]]
    with redirect_stdout(out):
        exec(compile(adapted, "verified-v523-edge-check.py", "exec"),
             {"__file__": str(here / "verifica.py"), "edge_settings": settings})
finally:
    sys.argv = argv
results = json.loads(out.getvalue())["results"]
print(json.dumps({"schema": settings["schema"], "protocolSha256": hashlib.sha256(config).hexdigest(),
                  "results": results, "nativeStarted": False, "scientificClosure": False},
                 indent=2, sort_keys=True))
