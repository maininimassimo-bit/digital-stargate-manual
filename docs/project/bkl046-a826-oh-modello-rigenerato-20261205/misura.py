"""Measure the regenerated A826 sky model around the frozen OH doublet."""
import hashlib
import json
from pathlib import Path
import sys

source, runtime, output = sys.argv[1:]
sys.path.insert(0, runtime)
import numpy as np
from astropy.io import fits

pins = {
    "SKY_LINES.fits": "475ba033ee381964e250f2f6b6ebf795fc6d2f4efa789ce54feaacad6723fe69",
    "SKY_SPECTRUM.fits": "1e3107dd9445b830bc2b00f0ff6e87e34755ad8fd5177d206a7bcfdf4fa70035",
    "SKY_CONTINUUM.fits": "ea37217ea1450a1984a9a26b0f00256576f0d50393341b0933d9854d54a7cb5f",
}

def read(name, units):
    path = Path(source) / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != pins[name]:
        raise ValueError(f"{name}: digest mismatch")
    with fits.open(path) as hdus:
        table = hdus[1]
        for field, unit in units.items():
            if table.columns[field].unit != unit:
                raise ValueError(f"{name}: unit mismatch for {field}")
        return {name: np.array(table.data[name]) for name in table.columns.names}

density = "10**(-20)*erg/s/cm**2/Angstrom"
line_unit = "10**(-20)*erg/(s cm^2 arcsec^2)"
lines = read("SKY_LINES.fits", {"lambda": "Angstrom", "flux": line_unit})
spectrum = read("SKY_SPECTRUM.fits", {"lambda": "Angstrom", "data": density})
continuum = read("SKY_CONTINUUM.fits", {"lambda": "Angstrom", "flux": density})
wave = spectrum["lambda"]
step = .3125
if not np.array_equal(wave, continuum["lambda"]) or not np.all(np.diff(wave) == step):
    raise ValueError("Spectrum and continuum must use the same intact sampling grid")
center = 6568.780
nearest = sorted(range(len(lines["lambda"])), key=lambda i: abs(lines["lambda"][i] - center))[:2]
nearest.sort(key=lambda i: lines["lambda"][i])
components = [
    {"name": str(lines["name"][i]).strip(), "wavelengthAngstrom": float(lines["lambda"][i]),
     "analyticGroup": int(lines["group"][i]), "flux": float(lines["flux"][i])}
    for i in nearest
]
if (not all(row["name"].startswith("OH(1601)") and row["analyticGroup"] == 3 and
            abs(row["wavelengthAngstrom"] - center) < .02 and np.isfinite(row["flux"]) and
            row["flux"] > 0 for row in components) or np.any(lines["dq"][nearest])):
    raise ValueError("Expected unflagged OH model components missing")
regions = {}
for key, (low, high) in {"blue": (-5, -2.5), "core": (-.625, .625), "red": (2.5, 5)}.items():
    selected = (wave - center >= low) & (wave - center <= high)
    data = spectrum["data"][selected]
    base = continuum["flux"][selected]
    if not len(data) or np.any(spectrum["dq"][selected]) or not np.all(np.isfinite(data) & np.isfinite(base)):
        raise ValueError(f"Invalid spectrum in {key}")
    regions[key] = {"offsetIntervalAngstrom": [low, high], "sampleCentersAngstrom": wave[selected].tolist(),
                    "medianSpectrumMinusContinuum": float(np.median(data - base))}
report = {
    "inputSHA256": pins, "lineFluxUnit": line_unit, "spectralFluxDensityUnit": density,
    "centerAngstrom": center, "sampleSpacingAngstrom": step, "components": components,
    "sumAnalyticLineFlux": sum(row["flux"] for row in components), "regions": regions,
    "scope": "Native sky model products. Spectrum-minus-continuum median diagnostics and analytic line flux are separate quantities.",
    "closure": {"residualAttribution": False, "scientificEquivalence": False},
}
with Path(output).open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(report, stream, sort_keys=True, indent=2)
    stream.write("\n")
