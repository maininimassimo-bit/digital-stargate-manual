"""Measure registered disjoint visits with the frozen v687 extraction models."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

archive, work, runtime, support = map(Path, sys.argv[1:])
sys.path[:0] = [str(runtime), str(support)]
import numpy as np
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
from scipy.optimize import least_squares

warnings.filterwarnings("ignore", category=FITSFixedWarning)

def read(path, pin=None):
    raw = path.read_bytes()
    if pin is not None and sha256(raw).hexdigest() != pin:
        raise ValueError(f"Different pinned source: {path.name}")
    return raw

base_dir = archive / "BKL046-SPCC-NGC1850-MUSE-colori-epoca-v687"
source = base_dir / "misura.py"
code_pin = "0232187b6f652fa19c73e88caa0cb469304a988f1333a3d24fb3592aba3a6914"
read(source, code_pin)
api = runpy.run_path(str(source))
api["modules"].__globals__.update(np=np, fits=fits, WCS=WCS, least_squares=least_squares)
model, base = api["modules"](archive, archive / "BKL046-SPCC-NGC1850-MUSE-PSF-v685")
bands = api["passbands"](archive, base)

protocol_pin = "c877ab18d8dfbd29694fd412c0698bdc0af0a7398d823e33791a18590b350885"
p = json.loads(read(work / "protocollo-spettri.json", protocol_pin))
astrometry = json.loads(read(work / "riscontro.json", p["reportSha256"]))
visits = {row["product"]:dict(row, diagnostic={"targetDiagnostic":list(row["targets"].values())})
          for row in astrometry["rows"] if row.get("pairCoveredAndMatched")}
manifest_raw = read(work / "acquisizione-spettri.json")
cuts = json.loads(manifest_raw)
for case, cut in zip(p["cases"], cuts, strict=True):
    if (case["product"], case["sourceId"]) != (cut["product"], cut["sourceId"]):
        raise ValueError("Spectral manifest changed scope")
    h = fits.getheader(work / cut["name"])
    low, high = visits[case["product"]]["mjd"]
    if h["INSTRUME"] != "MUSE" or not low - 1e-4 <= float(h["MJD-OBS"]) <= high + 1e-4:
        raise ValueError("Spectral observation identity differs")
historic_pin = "52d504c9a1c62c1d271004a34ae4ceecf91e4ac6084a266b7161a84883eb3e2d"
historic = json.loads(read(base_dir / "riscontro.json", historic_pin))
compare_pin = "128bceb72a8d27cc8169bc45caba6b754bc645a9220e745959aa426f2c212a05"
compare = json.loads(read(archive / "BKL046-SPCC-NGC1850-MUSE-cromatico-v693" / "riscontro.json", compare_pin))
bounds = [row["mjd"] for row in visits.values()] + [historic["observationWindowsMjd"][historic["pairVisit"]]]
for left, right in zip(sorted(bounds), sorted(bounds)[1:]):
    if left[1] >= right[0]:
        raise ValueError("Observation windows overlap")
results = api["measure"](cuts, visits, model, base, bands, work)
historic_pair = compare["instruments"]["singleVisit"]["muse"]
hst = compare["instruments"]["hst"]
a, b = base["A"], base["B"]

def direct(fit):
    return {name:trial["ratios"]["F673N"]/trial["ratios"]["F502N"]
            for name, trial in fit.items() if trial["eligible"]}

rows = []
for product, stars in results.items():
    first, second = direct(stars[a]), direct(stars[b])
    pair = {k:second[k]/first[k] for k in sorted(first.keys() & second.keys())}
    eligible_both = {k:pair[k]/historic_pair[k]-1 for k in pair if k in historic_pair}
    residual = [h/m-1 for h in hst.values() for m in pair.values()]
    rows.append(dict(product=product, midUtc=visits[product]["midUtc"], pairByModel=pair,
                     comparedTo20210206=eligible_both,
                     hstOverMuseMinusOne=[min(residual),max(residual)] if residual else None))
print(json.dumps(dict(schema="BKL046_NGC1850_MUSE_EXTENDED_COLOURS_RESULT_V1",
                      protocolSha256=protocol_pin, spectralManifestSha256=sha256(manifest_raw).hexdigest(),
                      extractionSha256=code_pin, historicalColourSha256=compare_pin,
                      referencePair=historic_pair, rows=rows, models=results,
                      certifiedVariability=False, nativeExecutions=0, scientificClosures=0),
                 indent=2, allow_nan=False))