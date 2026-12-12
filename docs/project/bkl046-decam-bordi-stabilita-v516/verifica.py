import hashlib
import json
import sys
from pathlib import Path

here = Path(__file__).parent
prior = here.parent / "BKL046-DECam-bordi-FITS-v512"
raw = (here / "protocollo.json").read_bytes()
settings = json.loads(raw)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def read_verified(name):
    data = (prior / name).read_bytes()
    if digest(data) != settings["inputs"][name]:
        raise ValueError(f"Pin v512 difforme: {name}")
    return data


source = read_verified("misura.py").decode("utf-8")
read_verified("acquisizione.json")
expected = json.loads(read_verified("riscontro.json"))
start = source.index('source=code.decode("utf-8")')
sys.argv = [str(prior / "misura.py"), settings["inputs"]["acquisizione.json"], "unused"]
context = {"__file__": sys.argv[0]}
exec(compile(source[:start], "verified-v512-loader.py", "exec"), context)

code = context["code"].decode("utf-8")
first, last = "side=plan[", "\nrows=[row for ref,tgt"
hook = "        strata={}"
estimator = code[code.index(first):code.index(last)]
if estimator.count(hook) != 1:
    raise ValueError("Punto di osservazione ambiguo")
observed = []


def capture(fit, support, residual):
    observed.append((fit, support.copy(), residual.copy()))


np = context["np"]
plan = context["plan"]
scope = {"np": np, "plan": plan, "frames": context["frames"], "capture": capture}
estimator = estimator.replace(hook, "        capture(fit, support, residual)\n" + hook)
exec(compile(estimator, "observed-v510-estimator.py", "exec"), scope)
rows = []
strips = settings["strips"]
strip_index = np.floor(strips * scope["cy"] / scope["height"]).astype(int)
band = settings["edgeBand"]
for pair in context["pairs"]:
    reference, target = pair["referenceVisit"], pair["targetVisit"]
    observed.clear()
    replay = scope["transfer"](reference, target)
    expected_rows = [r for r in expected["cases"] if (r["reference"], r["target"]) == (reference, target)]
    if len(replay) != len(expected_rows) or len(observed) != len(replay):
        raise ValueError("Copertura fit difforme")
    for result, historic, sample in zip(replay, expected_rows, observed, strict=True):
        if result["fitHalf"] != historic["fitHalf"] or result["fitHalf"] != sample[0]:
            raise ValueError("Fit difforme")
        for name, actual in result["held"].items():
            baseline = {k: v for k, v in historic["held"][name].items() if k != "relativeToCenter"}
            if actual != baseline:
                raise ValueError("Baseline v512 difforme")
        fit, support, residual = sample
        edge = scope["bands"][band] & support
        center = scope["center"] & (scope["parity"] != fit) & support
        for omitted in range(strips):
            keep = strip_index != omitted
            selected = [np.abs(residual[region & keep]) for region in (edge, center)]
            if min(map(len, selected)) < plan["minBlocks"]:
                raise ValueError("Supporto insufficiente dopo esclusione")
            edge_p95, center_p95 = (float(np.quantile(values, .95)) for values in selected)
            rows.append({"reference": reference, "target": target, "fitHalf": fit,
                         "omittedYStrip": omitted, "edgeBlocks": len(selected[0]),
                         "centerBlocks": len(selected[1]), "edgeP95": edge_p95, "centerP95": center_p95,
                         "edgeToCenterRatio": edge_p95 / center_p95})

ratios = [row["edgeToCenterRatio"] for row in rows]
print(json.dumps({"schema": settings["schema"], "protocolSha256": digest(raw),
                  "verifiedV512Baseline": True, "distinctPairs": len(context["pairs"]),
                  "exclusionResults": rows, "edgeP95Higher": sum(x > 1 for x in ratios),
                  "edgeToCenterRange": [min(ratios), max(ratios)],
                  "nativeStarted": False, "scientificClosure": False}, indent=2, sort_keys=True))
