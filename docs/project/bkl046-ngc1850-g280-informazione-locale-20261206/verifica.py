"""Measure geometric identifiability of Balmer lines in the archived G280 exposure."""
import hashlib
from itertools import product
import json
from pathlib import Path
import runpy
import sys
import types

from astropy.io import fits
import numpy as np
from scipy.special import ndtr

PINS = {
    "geometria.py": "944e19aba9e0f8f7004b948fc17ef4fbfcbb339c3e921289ea2011c373b8bf5a",
    "sovrapposizioni.py": "0c5819e3e610fac4b0a50840665950ef57a204c8f97b92b0e28a70bb67e60683",
    "sovrapposizioni-v1.json": "492d5ef7ec2f926330d8bb06b755d074baa6f22c755c670fe29fba9ef20608d1",
    "riscontro.json": "4367454e2789654fe5590e8b9526a227743dd205b03a766e08af0cd90f57b421",
}


def pinned(root, name):
    path = root / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != PINS[name]:
        raise ValueError(f"Different pin for {name}")
    return path


def profile(pixels, center, width):
    return ndtr((pixels + .5 - center) / width) - ndtr((pixels - .5 - center) / width)


def centers(model, coefficients, order, source, origin, columns):
    px, py, _ = model["polynomial"](coefficients, order, source)
    poly = np.polynomial.Polynomial(px)
    predicted = []
    for x in columns:
        roots = (poly + source[0] - origin[0] - x).roots()
        solutions = [r.real for r in roots if abs(r.imag) < 1e-9 and 0 <= r.real <= 1]
        if len(solutions) != 1:
            raise ValueError("Trace mapping did not give one on-chip solution")
        predicted.append(np.polynomial.polynomial.polyval(solutions[0], py) + source[1] - origin[1])
    return np.array(predicted)


def projection(vector, nuisance):
    u, singular, _ = np.linalg.svd(nuisance, full_matrices=False)
    rank = np.count_nonzero(singular > 1e-10 * singular[0])
    residual = vector - u[:, :rank] @ (u[:, :rank].T @ vector)
    normal = nuisance.T @ residual
    if np.linalg.norm(normal) > 1e-8 * np.linalg.norm(vector) * np.linalg.norm(nuisance):
        raise ValueError("Residual is not orthogonal to the nuisance model")
    return float((residual @ residual) / (vector @ vector)), int(rank)


def lens(dq, error, line, traces, width_x, width_y, target_dy):
    xy = np.array(line)
    x0, y0 = np.rint(xy).astype(int)
    columns = np.arange(x0 - 4, x0 + 5)
    rows = np.arange(y0 - 5, y0 + 6)
    window = np.ix_(rows, columns)
    errors = error[window]
    valid = (dq[window] == 0) & np.isfinite(errors) & (errors > 0)
    amplitude = profile(columns, xy[0], width_x)
    target = profile(rows[:, None], traces[0] + target_dy, width_y) * amplitude
    sampled_fraction = float(target[valid].sum() / target.sum())
    whitening = 1 / errors[valid]
    target_vector = target[valid] * whitening

    matrices = []
    for selected in (traces[1:2], traces[1:]):
        functions = [np.ones_like(target)] + [
            profile(rows[:, None], position, width_y) for position in selected
        ]
        terms = [
            (function * (columns == column))[valid] * whitening
            for column in columns for function in functions
        ]
        matrices.append(projection(target_vector, np.array(terms).T))
    return dict(sigmaDispersion=width_x, sigmaCrossDispersion=width_y, targetShiftY=target_dy,
                usablePixels=int(valid.sum()), usableLineTemplateMass=sampled_fraction,
                fractionInformationOneInterloper=matrices[0][0],
                fractionInformationAllListedInterlopers=matrices[1][0],
                nuisanceRankAll=matrices[1][1])


def main(root, output):
    model = runpy.run_path(str(pinned(root, "geometria.py")))
    supplied_module = types.ModuleType("geometria")
    supplied_module.__dict__.update(model)
    sys.modules["geometria"] = supplied_module
    overlap = runpy.run_path(str(pinned(root, "sovrapposizioni.py")))
    observed = json.loads(pinned(root, "sovrapposizioni-v1.json").read_bytes())
    initial = json.loads(pinned(root, "riscontro.json").read_bytes())
    config = overlap["config"](model["pinned"](root, "incrocio-stsci.txt"))
    origin = np.array(initial["pixelOriginFullChip"])
    target = np.array(initial["targetPeakInDirectXY"]) + origin
    results = {}
    with fits.open(model["pinned"](root, "ibch01vhq_flt.fits")) as frame:
        dq, error = frame["DQ"].data, frame["ERR"].data.astype(float)
        for label in ("Hbeta", "Halpha"):
            line = observed["windows"][label]
            x = np.arange(int(np.rint(line["xy"][0])) - 4, int(np.rint(line["xy"][0])) + 5)
            group = [("-1", target)] + [
                (row["order"], np.array(row["xyDirect"]) + origin) for row in line["traces"]
            ]
            predicted = [centers(model, config, order, source, origin, x) for order, source in group]
            values = [lens(dq, error, line["xy"], predicted, wx, wy, dy)
                      for wx, wy, dy in product((.8, 1.2, 1.8), (.75, 1.1, 1.6), (-.25, 0, .25))]
            results[label] = dict(traces=len(group) - 1, cases=values,
                                  peakToPeakFractionAll=[
                                      min(r["fractionInformationAllListedInterlopers"] for r in values),
                                      max(r["fractionInformationAllListedInterlopers"] for r in values),
                                  ])
    result = dict(schema="BKL046_G280_LOCAL_BALMER_INFORMATION_V1", results=results,
                  nuisanceIndependentByDetectorColumn=True, dataQualityMask="DQ=0",
                  usedFluxValues=False, extractedLineFlux=False, qualified=False)
    with output.open("x", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
