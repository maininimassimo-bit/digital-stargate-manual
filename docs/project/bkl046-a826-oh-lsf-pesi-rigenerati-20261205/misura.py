"""Project regenerated OH line weights onto the frozen ideal A826 channel."""
import ast
from hashlib import sha256
import io
import json
from math import erf
from pathlib import Path
import sys

root, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
import numpy as np
from astropy.io import fits


def verified(folder, name, pin):
    raw = (root / folder / name).read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"{name}: digest differs")
    return raw


historic = "BKL046-30Dor-A826-parametri-sottrazione-20261204"
kernel_pin = "7705c041cde01919a9efec808b1de93d0f0263add058ca63a6286a81247351ff"
history_pin = "1e50e97f233f0d8b24006bd4393760da6c9e100e37bb65a608da64f165cca538"
model_pin = "9ca27bc9b98c66d3d7ec18db6d1c587827893b916091684d3518dbebe658e751"
science_pin = "f1f6235369bce2331173a7a18a0e044627b92fb1cbfeed80715da371aaaca592"
candidate_pin = "de485d67f8b4ea4c7aca650854b3f819513b049ed93f166f8db1a3e364e57b11"
tree = ast.parse(verified(historic, "verifica-sottrazione.py", kernel_pin))
evaluate, = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "evaluation"]
scope = {"np": np, "erf": np.vectorize(erf, otypes=[float])}
exec(compile(ast.Module(body=[evaluate], type_ignores=[]), "pinned-LSF-kernel", "exec"), scope)
history = json.loads(verified(historic, "riscontro.json", history_pin))
model = json.loads(verified("BKL046-30Dor-A826-OH-modello-rigenerato-20261205", "riscontro-a.json", model_pin))
lines = np.array([6568.774, 6568.786])
if not np.allclose([c["wavelengthAngstrom"] for c in model["components"]], lines, rtol=0, atol=1e-10):
    raise ValueError("Unexpected doublet centres")
base = np.array([4.904604175552643, 4.904613135405744])
base /= base.sum()
fit = np.array([c["flux"] for c in model["components"]])
fit /= fit.sum()
center = history["a826CentralChannelAngstrom"]
doppler = history["reportedVelocitySpectralScale"]
grid = (center + np.linspace(-.625, .625, 501)) / doppler


def fractions(raw):
    result = []
    with fits.open(io.BytesIO(raw)) as hdus:
        for i in range(1, 25):
            table = hdus[f"CHAN{i:02}.SLICE_PARAM"].data
            order = {int(r["slice"]): r for r in table if int(r["ifu"]) == i}
            if len(table) != 48 or set(order) != set(range(1, 49)):
                raise ValueError("Wrong IFU coverage")
            for j in range(1, 49):
                parts = np.array([np.trapezoid(scope["evaluation"](order[j], grid, line), grid) for line in lines])
                if not np.all(np.isfinite(parts) & (parts > 0) & (parts < 1)):
                    raise ValueError("Invalid channel fraction")
                result.append((i, j, float(parts @ base), float(parts @ fit)))
    return np.array(result)


science = fractions(verified("BKL046-30Dor-A826-tabelle-effettive-ESO-20261204",
                            "M.MUSE.2023-07-03T08-26-04.283.fits", science_pin))
candidate = fractions(verified("BKL046-30Dor-A826-master-integrali-20261204",
                              "LSF-WFM-E-kit-1.0.fits", candidate_pin))
assert np.array_equal(science[:, :2], candidate[:, :2])
groups = {}
for key, mask in {"all": science[:, 0] > 0, "IFU24": science[:, 0] == 24}.items():
    s = science[mask]
    c = candidate[mask]
    checked = history["kernelResults"]["all" if key == "all" else "ifu24"]["scienceUnitDoubletInIdealCentralBinFraction"]["median"]
    if not np.isclose(np.median(s[:, 2]), checked, rtol=0, atol=1e-12):
        raise ValueError("Historical reference projection did not replay")
    groups[key] = {"slices": len(s),
                   "scienceMedianFraction": float(np.median(s[:, 3])),
                   "maxAbsoluteScienceReweightingPercentagePoints": float(100*np.max(np.abs(s[:, 3]-s[:, 2]))),
                   "medianCandidateMinusSciencePercentagePoints": float(100*np.median(c[:, 3]-s[:, 3])),
                   "candidateMinusScienceRangePercentagePoints": [float(x) for x in 100*np.array([np.min(c[:, 3]-s[:, 3]), np.max(c[:, 3]-s[:, 3])])]}
report = {"schema": "BKL046_A826_OH_FITTED_WEIGHTS_IDEAL_LSF_V1",
          "inputSHA256": {"kernel": kernel_pin, "history": history_pin, "skyModel": model_pin,
                          "scienceProfile": science_pin, "skyProfileCandidate": candidate_pin},
          "historicalNominalWeights": base.tolist(), "regeneratedFittedWeights": fit.tolist(),
          "perSliceReports": groups,
          "scope": "Unit-integral doublet projected onto an ideal channel before spatial resampling; excludes absolute sky intensity and cube residual.",
          "historicalSkyCandidateIdentityProved": False, "scientificClosure": False}
with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(report, stream, sort_keys=True, indent=2)
    stream.write("\n")
