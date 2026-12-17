"""Replay the three line fits with two empirical, conditional covariance scenarios."""
from hashlib import sha256
import json
from pathlib import Path
import sys

runtime, cube, hst, empirical, output = map(Path, sys.argv[1:])

def checked(path, expected):
    value = path.read_bytes()
    assert sha256(value).hexdigest() == expected
    return value

source = cube / "verifica.py"
raw = checked(source, "47441fb20540bba1392d6869c242065b53250f6d4c1f4a8d40f60f5019fe8b0b")
prior = json.loads(checked(cube / "riscontro.json",
                           "a7e6a4e3f35bfe8caf20e24a3b512e8798484a202551790875e00f65a7bf543d"))
noise = json.loads(checked(empirical,
                           "8d2c8e1d4778cb08957f9929feac6c133002141f76b7c12e6d819a414da4425e"))
head, anchor, _ = raw.decode().partition('with output.open("x",encoding="utf-8",newline="\\n") as stream:')
assert anchor
# Preserve the original fit, masks, support and acceptance checks.
needle = '            results.append(row)'
assert head.count(needle) == 1
head = head.replace(needle, needle + '\n' +
    '            diagnostics.append(refit(x, y, wavelength, summed, variance, rest_lines, fit_line))')
diagnostics = []
scope = {"__file__": str(source), "diagnostics": diagnostics}

def refit(x, y, wavelength, summed, variance, rest_lines, fit_line):
    np = scope["np"]
    original = scope["curve_fit"]
    step = float(np.median(np.diff(wavelength)))
    scenarios = []
    for row in noise["rows"]:
        if row["pixel"] != [x, y]:
            continue
        assert row["state"] == "EVALUATED"
        scale, rho = (row["sum"][key] for key in ("rms", "lag1"))
        assert scale > 0 and 0 <= rho < 1

        def correlated_fit(model, wave, signal, *, sigma, **options):
            lags = np.rint(np.abs(wave[:, None] - wave[None, :]) / step).astype(int)
            weighted = sigma * scale
            covariance = weighted[:, None] * weighted[None, :] * rho ** lags
            return original(model, wave, signal, sigma=covariance, **options)

        scope["curve_fit"] = correlated_fit
        try:
            fits = {key: fit_line(wavelength, summed, variance, rest)
                    for key, rest in rest_lines.items()}
        finally:
            scope["curve_fit"] = original
        record = dict(window=row["window"], empiricalRms=scale, empiricalLag1=rho, fits=fits)
        if all(fits[key]["status"] == "MEASURED" for key in ("ha", "n6583")):
            ha, nii = (fits[key]["integratedFluxInCubeUnits"] for key in ("ha","n6583"))
            record["ratio"] = nii / ha
        scenarios.append(record)
    assert len(scenarios) == 2
    return dict(pixel=[x,y], scenarios=scenarios)

scope["refit"] = refit
saved = sys.argv
try:
    sys.argv = [str(p) for p in (source, runtime, cube, hst, output)]
    exec(compile(head, str(source), "exec"), scope)
finally:
    sys.argv = saved

assert scope["results"] == prior["rows"]
assert len(diagnostics) == 6
for old, new in zip(prior["rows"], diagnostics, strict=True):
    assert old["musePixel"] == new["pixel"]
    new["baselineRatio"] = old.get("lineRatioN6583ToHa")

with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(dict(schema="BKL046_MUSE_LINE_FIT_COVARIANCE_SCENARIOS_V1",
                   baselineExactlyReplayed=True, noiseModel="Scaled AR1 spectral covariance by aperture",
                   selectedWindowsAreScenarios=True, jointLineCovarianceEstimated=False,
                   nativeExecutions=0, linesScientificallyQualified=False, rows=diagnostics),
              stream, sort_keys=True, indent=2, allow_nan=False)
    stream.write("\n")
