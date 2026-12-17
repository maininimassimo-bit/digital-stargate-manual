import hashlib
import json
import sys
from itertools import product
from pathlib import Path
from xml.etree import ElementTree as ET

root, curves, runtime = map(Path, sys.argv[1:4])
sys.path.insert(0, str(runtime))
import numpy as np
from astropy.io import fits

PINS = {
    "J0378": "4fd42b14dbdc87336651a506d40b2a111c6c8e9cff2bc6dfdade86b49dea7f94",
    "J0395": "379c32a5e91c7fa6d0c030afdb5848383a4d5c51ea03e09fa7ba733794063804",
    "gSDSS": "9413d9963a81d7bb787bcbd4b6f5837f2e1081569288328dd5e09040a3b9c2fb",
    "rSDSS": "beb932baa3758fed4211fad4662d030810dfc1a149a0a2c77c9799e78d4dae24",
}
MIN_WEIGHT, MIN_SNR = .95, 10.0

def read_curve(name, pin):
    raw = (curves / f"{name}.xml").read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError(f"Passband changed: {name}")
    tree = ET.fromstring(raw)
    values = np.asarray([[float(e.text) for e in row] for row in tree.findall(".//{*}TR")])
    wave, response = values.T
    if np.any(np.diff(wave) <= 0) or np.any(response < 0):
        raise ValueError("Invalid passband")
    return wave, response

def read_spectrum(row):
    filename = root / row["filename"]
    if hashlib.sha256(filename.read_bytes()).hexdigest() != row["sha256"]:
        raise ValueError("Spectral FITS hash mismatch")
    with fits.open(filename) as hdus:
        head = hdus[0].header
        if str(head["OBSID"]) != row["obsid"] or head["VACUUM"] not in (True, "T"):
            raise ValueError("Unexpected OBSID or wavelength convention")
        data = hdus["COADD"].data
        wave, flux, ivar = (data[key].ravel().astype(float) for key in ("WAVELENGTH", "FLUX", "IVAR"))
        if not np.all(np.diff(wave) > 0):
            raise ValueError("Unordered wavelength bins")
        andmask, ormask = (data[key].ravel() for key in ("ANDMASK", "ORMASK"))
        valid = np.isfinite(flux) & np.isfinite(ivar) & (ivar > 0) & (andmask == 0) & (ormask == 0)
        edges = np.empty(len(wave) + 1)
        edges[1:-1] = np.sqrt(wave[1:] * wave[:-1])
        edges[0] = wave[0]**2 / edges[1]
        edges[-1] = wave[-1]**2 / edges[-2]
        return dict(edges=edges, flux=flux, ivar=ivar, valid=valid, **row)

def integrate_two(a, b, curve):
    wave, response = curve
    grid = np.unique(np.concatenate([wave, a["edges"], b["edges"]]))
    grid = grid[(grid >= wave[0]) & (grid <= wave[-1])]
    left, right = grid[:-1], grid[1:]
    mid = (left + right) / 2
    t0, tm, t1 = (np.interp(x, wave, response) for x in (left, mid, right))
    ab = (right-left)*(t0/left + 4*tm/mid + t1/right)/6
    photon = (right-left)*(t0*left + 4*tm*mid + t1*right)/6
    positions = [np.searchsorted(s["edges"], mid, side="right")-1 for s in (a,b)]
    common = np.ones(len(mid), dtype=bool)
    for s, i in zip((a,b), positions):
        inside = (i >= 0) & (i < len(s["flux"]))
        common &= inside & s["valid"][i.clip(0, len(s["flux"])-1)]
    covered = float(ab[common].sum()/ab.sum())
    values = []
    for s, i in zip((a,b), positions):
        weights = np.bincount(i[common], weights=photon[common], minlength=len(s["flux"]))
        used = weights > 0
        total = float(np.dot(weights[used], s["flux"][used]))
        variance = float(np.sum(weights[used]**2 / s["ivar"][used]))
        values.append(dict(weightedFlux=total, snrDiagonal=total/np.sqrt(variance) if variance > 0 else None))
    flux_a, flux_b = (v["weightedFlux"] for v in values)
    magnitude = float(-2.5*np.log10(flux_b/flux_a)) if min(flux_a,flux_b) > 0 else None
    qualified = covered >= MIN_WEIGHT and all(v["snrDiagonal"] is not None and v["snrDiagonal"] >= MIN_SNR for v in values)
    return dict(commonABWeight=covered, diagnosticDeltaMag=magnitude, passesCoverageSNR=qualified, flux=values)

raw = (root / "acquisizione-lamost.json").read_bytes()
data = [read_spectrum(row) for row in json.loads(raw)]
filters = {name: read_curve(name, pin) for name, pin in PINS.items()}
pairs = []
for a,b in product([s for s in data if s["source"] == 418], [s for s in data if s["source"] == 612]):
    bands = {name: integrate_two(a,b,curve) for name, curve in filters.items()}
    colors = {}
    for left,right in (("J0378","J0395"),("gSDSS","rSDSS")):
        x,y = bands[left],bands[right]
        diag = [x["diagnosticDeltaMag"],y["diagnosticDeltaMag"]]
        colors[f"{left}-{right}"] = dict(
            diagnosticDeltaMag=diag[0]-diag[1] if None not in diag else None,
            passesCoverageSNR=x["passesCoverageSNR"] and y["passesCoverageSNR"])
    pairs.append(dict(obsid=[a["obsid"],b["obsid"]], dates=[a["date"],b["date"]],
                      sameNight=a["date"]==b["date"], bands=bands, colors=colors))
print(json.dumps(dict(manifestSha256=hashlib.sha256(raw).hexdigest(), curvePins=PINS,
                      minCommonABWeight=MIN_WEIGHT, minDiagonalSNR=MIN_SNR,
                      pairs=pairs), indent=2, allow_nan=False))
