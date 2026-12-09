"""Retest the fixed M20 holdout with continuum-subtracted, locally centered lines."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np


source, root = map(Path, sys.argv[1:])
raw = source.read_bytes()
assert sha256(raw).hexdigest() == "f72d41185b214529c616c72e0c94aba0ae73ea117420e0eca9cf595dd1cfe37c"
original = "sum(line[\"flux\"] for line in measured)])"
assert raw.decode().count(original) == 1
patched = raw.decode().replace(original, "sum(line[\"flux\"] for line in measured),int(key)])")
statements = []
for node in ast.parse(patched).body:
    if isinstance(node, ast.Assign) and any(isinstance(target, ast.Tuple) for target in node.targets):
        break
    statements.append(node)
namespace = {"__name__": "frozen_m20_cohort"}
sys.argv[1] = str(root)
exec(compile(ast.Module(body=statements, type_ignores=[]), str(source), "exec"), namespace)
cohort, prior = namespace["support"]()
assert cohort.shape == (53, 8)
x, y, ha, r, i, dap, nominal, fiber = cohort.T
r_i = np.c_[r, i]
evaluate = namespace["evaluate"]
radius = namespace["RADIUS"]

spectra = root / "BKL046-M20-LVM-Fibre-15922-20261209"
local = namespace["local_integrator"](spectra / "misura.py")
assert namespace["digest"](spectra / "diretto.npz") == prior["sha256"]["diretto.npz"]
with np.load(spectra / "diretto.npz", allow_pickle=False) as data:
    wave = data["wave"]
    indices = {int(key): j for j, key in enumerate(data["fiber"])}
    measured = []
    for key in fiber.astype(int):
        j = indices[key]
        flux, ivar, mask = (data[key][j] for key in ("flux", "ivar", "mask"))
        rest = np.array([6548.05, 6562.80, 6583.45])
        offset = wave - rest[1]
        valid = np.isfinite(flux) & np.isfinite(ivar) & (ivar > 0) & (mask == 0)
        side = (np.abs(offset) >= 4.5) & (np.abs(offset) <= 7.5)
        core = np.abs(offset) <= 2.5
        assert valid[side | core].all()
        design = np.c_[np.ones(side.sum()), offset[side]]
        weights = np.sqrt(ivar[side])
        continuum = np.linalg.lstsq(design * weights[:, None], flux[side] * weights, rcond=None)[0]
        line = np.maximum(0, flux[core] - continuum[0] - continuum[1] * offset[core])
        shift = float(line @ offset[core] / line.sum())
        assert abs(shift) <= 1.5
        estimates = [local(wave, flux, ivar, mask, wavelength * (1 + shift / rest[1]), 2.5)
                     for wavelength in rest]
        assert all(row and row["snrDiagonal"] >= 10 for row in estimates)
        measured.append(dict(fiber=int(key), hAlphaCentroidRelativeToAirAngstrom=shift,
                             fluxes=[row["flux"] for row in estimates]))

centered_lines = np.array([row["fluxes"] for row in measured])
centered_total = centered_lines.sum(axis=1)
assert centered_total.shape == nominal.shape
folds = []
for fold in prior["folds"]:
    if not fold.get("estimable", True):
        continue
    sx, sy = fold["quadrant"]
    test = np.flatnonzero((sx*x >= 0) & (sy*y >= 0))
    train = np.flatnonzero(np.hypot(np.minimum(sx*x, 0), np.minimum(sy*y, 0)) > 2*radius)
    assert (len(train), len(test)) == (fold["train"], fold["test"])
    baseline = evaluate(r_i, ha, train, test)
    predictors = dict(dap_sum=dap, direct_sum=nominal, centered_sum=centered_total,
                      centered_ha=centered_lines[:, 1])
    rmse = {name: float(evaluate(np.c_[r_i, values], ha, train, test))
            for name, values in predictors.items()}
    for name in ("dap_sum", "direct_sum"):
        assert np.isclose(rmse[name], fold["rmse"][name], rtol=0, atol=1e-10)
    augmented = np.c_[r_i, centered_total]
    def gain(fit, score):
        return 1-float(evaluate(augmented, ha, fit, score))/float(evaluate(r_i, ha, fit, score))
    minus_train = [gain(train[train != item], test) for item in train]
    minus_test = [gain(train, test[test != item]) for item in test]
    sensitivity = dict(omitTrainOne=[min(minus_train), max(minus_train)],
                       omitTestOne=[min(minus_test), max(minus_test)])
    folds.append(dict(quadrant=fold["quadrant"], train=len(train), test=len(test), rmse=rmse,
                      centeredSingleDeletionSensitivity=sensitivity,
                      rmseRi=float(baseline), reductions={name:1-error/baseline for name,error in rmse.items()}))

print(json.dumps(dict(apertures=len(measured), sourceExposure=15922, baselineReproduced=True, folds=folds,
                      centeredLines=measured, photometricCalibrationAccepted=False,
                      independentExposure=False, scientificClosure=False), sort_keys=True))

