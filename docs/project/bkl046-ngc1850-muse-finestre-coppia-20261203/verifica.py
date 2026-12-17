"""Split NGC 1850 double colours using frozen air-wavelength windows."""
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

protocol_sha = "fe8e74bd83b7815502446766ebd3c62d6d588455c3d204d28a56a1ce71be0882"
p = json.loads(read(work / "protocollo.json", protocol_sha))
kwargs = dict(np=np, fits=fits, WCS=WCS, least_squares=least_squares)
v687 = archive / "BKL046-SPCC-NGC1850-MUSE-colori-epoca-v687"
v686 = archive / "BKL046-SPCC-NGC1850-MUSE-epoche-v686"
ext = archive / "BKL046-NGC1850-MUSE-visite-estese-20261203"
v689 = archive / "BKL046-SPCC-NGC1850-MUSE-righe-v689"
source = v687 / "misura.py"
read(source, p["v687Sha256"])
measure = runpy.run_path(str(source))
measure["modules"].__globals__.update(kwargs)
model, base = measure["modules"](archive, archive / "BKL046-SPCC-NGC1850-MUSE-PSF-v685")
bands = {name:tuple(curve) for name, curve in measure["passbands"](archive, base).items()}
curve_names = {id(wave):band for band, (wave, _) in bands.items()}
source = v689 / "separa-righe.py"
read(source, p["v689Sha256"])
alter = runpy.run_path(str(source))["smooth_lines"]
alter.__globals__.update(np=np, SIDEBANDS=p["sidebandsAirAngstrom"])

new = json.loads(read(ext / "riscontro-spettri.json", p["colourReportSha256"]))
new_cuts = json.loads(read(ext / "acquisizione-spettri.json", p["spectralManifestSha256"]))
reg = json.loads(read(ext / "riscontro.json", p["registrationSha256"]))
old = json.loads(read(v687 / "riscontro.json",
    "52d504c9a1c62c1d271004a34ae4ceecf91e4ac6084a266b7161a84883eb3e2d"))
old_reg = json.loads(read(v686 / "riscontro.json", measure["EPOCH_PIN"]))
old_cuts = json.loads(read(v686 / "ritagli.json", measure["CUT_PIN"]))
ref = old["pairVisit"]
ref_visit, = [v for v in old_reg["products"] if v["product"] == ref]
old_centers = {v["sourceId"]:v["cutoutCenterWorld"] for v in ref_visit["diagnostic"]["targetDiagnostic"]
               if v["coveredAndMatched"]}
new_centers = {v["product"]:{sid:row["cutoutCenterWorld"] for sid,row in v["targets"].items()
                            if row["coveredAndMatched"]}
               for v in reg["rows"] if v.get("pairCoveredAndMatched")}
centers = new_centers | {ref:old_centers}
expected = new["models"] | {ref:old["models"][ref]}
scopes = [(ext, cut) for cut in new_cuts] + [(v686,cut) for cut in old_cuts if cut["product"] == ref]
if len(scopes) != 8:
    raise ValueError("Frozen spectral cutout set changed")

replay_drift = {'new':0., 'reference':0.}

def evaluate(folder, cut):
    product, sid = cut["product"], cut["sourceId"]
    file = folder / cut["name"]
    wanted = expected[product][sid]
    samples = []
    def pinned(path, key):
        if path != file or key != sid:
            raise ValueError("Unexpected source")
        raw = read(path, cut["sha256"])
        if len(raw) != cut["bytes"]:
            raise ValueError("Unexpected FITS size")
        return raw
    def synthetic(air, flux, tw, tr):
        band = curve_names[id(tw)]
        full, cover = base["synthetic"](air, flux, tw, tr)
        replaced = {name:base["synthetic"](air, alter(air,flux,band,win),tw,tr)[0]
                    for name, win in p["windowsAirAngstrom"].items()}
        if full <= 0 or min(replaced.values()) <= 0:
            raise ValueError("Non-positive synthetic count")
        samples.append((band,dict(full=full,replaced=replaced)))
        return full, cover
    trials = model["extract"]({**base,"pinned":pinned,"synthetic":synthetic}, file, sid,
                              centers[product][sid], bands)
    if set(trials) != set(wanted) or len(samples) != len(trials)*len(bands):
        raise ValueError("Fit models differ")
    output = {}
    for i, (name, trial) in enumerate(trials.items()):
        if not trial["eligible"] or not wanted[name]["eligible"]:
            raise ValueError("Original model eligibility differs")
        item = dict(samples[i*len(bands):(i+1)*len(bands)])
        if set(item) != set(bands):
            raise ValueError("Band order mismatch")
        for band, flux in item.items():
            previous = wanted[name]["filters"][band]["counts"]
            group = "reference" if product == ref else "new"
            replay_drift[group] = max(replay_drift[group], abs(flux["full"]/previous-1))
            np.testing.assert_allclose(flux["full"], previous, rtol=1e-6 if product == ref else 1e-12,
                                       atol=0, err_msg=f"{product} {sid} {name} {band}")
        output[name] = item
    return output

records = {}
for folder, cut in scopes:
    records.setdefault(cut["product"],{})[cut["sourceId"]] = evaluate(folder, cut)

a, b = base["A"], base["B"]
prior_rows = {r["product"]:r for r in new["rows"]}
def band_log(stars, model_name, band, window=None):
    def flux(star):
        row = stars[star][model_name][band]
        return row["full"] if window is None else row["replaced"][window]
    return np.log(flux(b)/flux(a))

rows = []
for product in new_centers:
    window_results = {}
    for width in p["windowsAirAngstrom"]:
        entries = {}
        for name in sorted(records[product][a]):
            def delta(band, window=None):
                return band_log(records[product],name,band,window)-band_log(records[ref],name,band,window)
            red, blue = delta("F673N"), delta("F502N")
            red_replaced, blue_replaced = delta("F673N",width), delta("F502N",width)
            parts = [red-blue, red_replaced-blue_replaced, red-red_replaced, -(blue-blue_replaced)]
            np.testing.assert_allclose(parts[0], sum(parts[1:]), rtol=0, atol=1e-12)
            np.testing.assert_allclose(np.expm1(parts[0]),prior_rows[product]["comparedTo20210206"][name],
                                       rtol=0,atol=4e-6)
            entries[name] = dict(zip(("full","bothWindowsReplaced","redWindow","blueWindow"),
                                     np.expm1(parts).tolist(), strict=True))
        window_results[width] = entries
    rows.append(dict(product=product, midUtc=prior_rows[product]["midUtc"], byWindow=window_results))

print(json.dumps(dict(schema="BKL046_NGC1850_MUSE_PAIRED_LINE_WINDOWS_RESULT_V1",
                      protocolSha256=protocol_sha, maxRelativeCountDrift=replay_drift, visits=rows,
                      counts=records, nativeExecutions=0, scientificClosures=0), indent=2, allow_nan=False))