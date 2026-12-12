"""Trace A826's historical sky subtraction and evaluate the adjacent-release LSF."""
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
import tarfile

root, work, runtime, scipy_path, output = map(Path, sys.argv[1:])
sys.path[:0] = [str(runtime), str(scipy_path)]
import numpy as np
from astropy.io import fits
from scipy.special import erf

def verified(path, pin):
    content = path.read_bytes()
    if sha256(content).hexdigest() != pin:
        raise ValueError(f"Different content: {path.name}")
    return content

kits = {
    "1.6": "6c4715cd3e3a1a9986a319a256ccbbdb0d992931c8ada342c1de40635bed44d6",
    "1.6.2": "a4e3ad0074d4487e65631b539ae64efc950aab7a881b79f0ee8e97e6e7802a4a",
}
calibration = root / "BKL046-30Dor-A826-mappa-calibrazioni-20261204"
sources = {}
members = ("muse_postproc.c", "muse_sky_old.c", "muse_lsf_params.c", "muse_sky_lines.c",
           "muse_rvcorrect.c", "muse_sky_subtract.c", "muse_create_sky.c", "muse_scipost.c")
for version, pin in kits.items():
    with tarfile.open(fileobj=io.BytesIO(verified(calibration / f"muse-kit-{version}.tar.gz", pin))) as kit:
        data = kit.extractfile(f"muse-kit-{version}/muse-{version}.tar.gz").read()
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        sources[version] = {}
        for member in members:
            folder = "recipes" if member in ("muse_create_sky.c", "muse_scipost.c") else "muse"
            raw = archive.extractfile(f"muse-{version}/{folder}/{member}").read()
            if raw != (work / version / member).read_bytes():
                raise ValueError(f"Extracted reference differs: {version}/{member}")
            sources[version][member] = raw.decode()

s = sources["1.6"]
t = sources["1.6.2"]
for member in members:
    if member != "muse_postproc.c" and s[member] != t[member]:
        raise ValueError(f"Adjacent implementations differ: {member}")

def region(text, start, end):
    return text.split(start, 1)[1].split(end, 1)[0]

path_start = "/* do flux calibration (before sky subtraction!), if possible */"
path_end = "/* carry out radial velocity correction, if specified */"
post_region = [region(blob["muse_postproc.c"], path_start, path_end) for blob in (s, t)]
if post_region[0] != post_region[1]:
    raise ValueError("Adjacent exposure calibration and subtraction paths differ")
if "muse_sky_subtract_lines_old(pt, aProp->sky_lines, aProp->lsf_params)" not in post_region[0]:
    raise ValueError("Missing subtraction with input line list and per-slice LSF")
fit_copy = region(s["muse_sky_old.c"], "muse_sky_lines_fit_old(cpl_table *aSpectrum, cpl_table *aLines)", "muse_sky_subtract_lines_old")
if "muse_sky_lines_apply_strength(aLines, p->line_strength);" not in fit_copy:
    raise ValueError("Missing strength transfer from fit")
strength = region(s["muse_sky_lines.c"], "muse_sky_lines_apply_strength(cpl_table *aLines", "muse_sky_lines_cut(")
if '*flux *= cpl_array_get(aStrength, *group, NULL);' not in strength or '"lambda"' in strength:
    raise ValueError("Unexpected change to fitted line column propagation")
lsf_apply = region(s["muse_lsf_params.c"], "muse_lsf_params_apply(const muse_lsf_params *aLsfParams,", "muse_lsf_params_spectrum(")
if "aLsfParams->offset" in lsf_apply or "aLsfParams->refraction" in lsf_apply:
    raise ValueError("Unexpected use of offset or refraction in slice LSF")
if "sqrt((1. + rvoffset * cinv) / (1. - rvoffset * cinv))" not in s["muse_rvcorrect.c"]:
    raise ValueError("Unexpected radial velocity convention")

log_path = root / "BKL046-30Dor-A826-origine-e-archivio-20261204" / "pipeline-A826.log"
log_pin = "c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39"
log = verified(log_path, log_pin).decode()
block = "MUSE.2014-08-19T08:39:12.569_sky.rblog"
sky_lines = [l for l in log.splitlines() if l.startswith(f"[{block}]")]
offset, = [float(m[1]) for l in sky_lines if (m := re.search(r"refraction index=1\+0, offset=([0-9.]+) Angstrom", l))]
exposures = []
for m in re.finditer(r"^\[([^]]+_pst\.rblog)\].*muse_scipost --skymethod=subtract-model", log, re.M):
    name = m[1]
    rows = [l for l in log.splitlines() if l.startswith(f"[{name}]")]
    markers = ["muse_scipost --skymethod=subtract-model", "Loaded (merged) slice LSF params",
               "Loaded sky lines from", "Loaded sky continuum from", "Starting flux calibration",
               "Starting sky subtraction of 1152 slices", "Correcting data for barycentric radial velocity",
               'Saving pixel table as "PIXTABLE_REDUCED_0001.fits"']
    idx = []
    for marker in markers:
        j, = [i for i, line in enumerate(rows) if marker in line]
        idx.append(j)
    if idx != sorted(idx) or any("sky fit" in line.lower() for line in rows):
        raise ValueError(f"Unexpected historical phase order: {name}")
    line, tail = [rows[j].split('"')[1].rsplit("/", 1)[-1] for j in idx[2:4]]
    velocity = float(re.search(r"velocity of ([+-]?\d+\.\d+) km/s", rows[idx[6]])[1])
    exposures.append({"block": name, "lineInput": line, "continuumInput": tail, "velocityKmS": velocity,
                      "sourceLogLineNumbers": [log.splitlines().index(rows[j]) + 1 for j in idx]})
if len(exposures) != 4 or len({(e["lineInput"], e["continuumInput"], e["velocityKmS"]) for e in exposures}) != 1:
    raise ValueError("Unexpected A826 postprocessing census")
beta = exposures[0]["velocityKmS"] / 299792.458
doppler = np.sqrt((1 + beta) / (1 - beta))

data_dir = root / "BKL046-30Dor-OH-modelli-cielo-e-controlli-20261204"
cube_pin = "38cbce2f1540fe42cf1e6893e6c86f15710104b6b2add9faF02A966555CC6C7A".lower()
with fits.open(io.BytesIO(verified(data_dir / "A826.fits", cube_pin))) as cube:
    hdr = cube["DATA"].header
    if hdr["CTYPE3"] != "AWAV" or hdr["CUNIT3"] != "Angstrom" or hdr["CD3_3"] != 1.25:
        raise ValueError("Unexpected spectral axis")
    wave = hdr["CRVAL3"] + (np.arange(1, hdr["NAXIS3"] + 1) - hdr["CRPIX3"]) * hdr["CD3_3"]
lines = np.array([6568.774, 6568.786])
weights = np.array([4.904604175552643, 4.904613135405744])
weights /= weights.sum()
center = float(wave[np.argmin(abs(wave - np.mean(lines) * doppler))])
science_file = root / "BKL046-30Dor-A826-tabelle-effettive-ESO-20261204" / "M.MUSE.2023-07-03T08-26-04.283.fits"
science_pin = "f1f6235369bce2331173a7a18a0e044627b92fb1cbfeed80715da371aaaca592"
candidate_file = root / "BKL046-30Dor-A826-master-integrali-20261204" / "LSF-WFM-E-kit-1.0.fits"
candidate_pin = "de485d67f8b4ea4c7aca650854b3f819513b049ed93f166f8db1a3e364e57b11"

def evaluation(row, points, wl):
    def poly(name):
        return np.polynomial.polynomial.polyval(wl - 7000., np.asarray(row[name], float))
    width = poly("lsf_width")
    h3, h4, h5, h6 = [poly(f"hermit{i}") for i in range(3, 7)]
    if not np.isfinite(width) or width <= 0:
        raise ValueError("Invalid LSF width")
    slit, bins = (float(row[tag]) / (2 * width) for tag in ("slit_width", "bin_width"))
    if min(slit, bins) <= 0:
        raise ValueError("Invalid rectangular convolution widths")
    coeff = [-2.5 * np.sqrt(6) * h4 + 1.5 * np.sqrt(5) * h6,
             10 * np.sqrt(3) * h3 - 3 * np.sqrt(15) * h5,
             5 * np.sqrt(6) * h4 - 6 * np.sqrt(5) * h6,
             2 * np.sqrt(15) * h5, 2 * np.sqrt(5) * h6]
    def g(x):
        return (np.exp(-.5 * x*x) + np.polynomial.polynomial.polyval(x, coeff) * np.exp(-x*x) / 60
                + x * np.sqrt(np.pi / 2) * erf(x / np.sqrt(2)))
    x = (points - wl) / width
    numerator = g(x + slit + bins) - g(x + slit - bins) - g(x - slit + bins) + g(x - slit - bins)
    return numerator / (np.sqrt(32 * np.pi) * bins * slit * width)

def doublet(row, wave_grid, shift=0.):
    return sum(weight * evaluation(row, wave_grid - shift, line) for line, weight in zip(lines, weights, strict=True))

def metrics(blob):
    results = {}
    grid = float(lines.mean()) + np.linspace(-7, 7, 2801)
    fine = center + np.linspace(-.625, .625, 501)
    with fits.open(io.BytesIO(blob)) as hdus:
        for i in range(1, 25):
            table = hdus[f"CHAN{i:02}.SLICE_PARAM"].data
            expected = {(i, j) for j in range(1, 49)}
            if len(table) != 48 or {(int(r["ifu"]), int(r["slice"])) for r in table} != expected:
                raise ValueError("Missing or repeated parameter table rows")
            for row in table:
                profile = doublet(row, grid)
                flux = float(np.trapezoid(profile, grid))
                if not .99 < flux < 1.01:
                    raise ValueError("Kernel does not have unit integrated flux")
                peak = int(profile.argmax())
                half = profile[peak] / 2
                left, = [ix for ix in range(peak) if profile[ix] < half <= profile[ix+1]]
                right, = [ix for ix in range(peak, len(grid)-1) if profile[ix] >= half > profile[ix+1]]
                x0 = np.interp(half, profile[left:left+2], grid[left:left+2])
                x1 = np.interp(half, profile[right:right+2][::-1], grid[right:right+2][::-1])
                projected_fraction = float(np.trapezoid(doublet(row, fine / doppler), fine / doppler))
                adjusted = float(np.trapezoid(doublet(row, fine / doppler, offset), fine / doppler))
                results[(i, int(row["slice"]))] = (float(x1 - x0), projected_fraction, adjusted - projected_fraction, flux)
    return results

q = metrics(verified(science_file, science_pin))
c = metrics(verified(candidate_file, candidate_pin))
def stats(values):
    return dict(n=len(values), minimum=float(np.min(values)), median=float(np.median(values)),
                medianAbsolute=float(np.median(np.abs(values))), maximum=float(np.max(values)))

numerics = {}
for group, ids in (("all", sorted(q)), ("ifu24", sorted(key for key in q if key[0] == 24))):
    sc, ca = (np.array([tab[i] for i in ids]) for tab in (q, c))
    numerics[group] = {
        "scienceKernelFwhmAngstrom": stats(sc[:, 0]), "skyCandidateKernelFwhmAngstrom": stats(ca[:, 0]),
        "candidateVsScienceFwhmPct": stats(100 * (ca[:, 0] / sc[:, 0] - 1)),
        "scienceUnitDoubletInIdealCentralBinFraction": stats(sc[:, 1]),
        "candidateMinusScienceIdealBinPercentagePoints": stats(100 * (ca[:, 1] - sc[:, 1])),
        "nonpipelineFitOffsetInjectionIdealBinPercentagePoints": stats(100 * sc[:, 2]),
        "scienceKernelArea": stats(sc[:, 3]),
    }
report = {
    "schema": "BKL046_A826_HISTORICAL_SUBTRACTION_AND_LSF_V1",
    "logSha256": log_pin, "cutoutSha256": cube_pin, "scienceProfilesSha256": science_pin,
    "historicalSkyCandidateProfilesSha256": candidate_pin, "kitPins": kits,
    "exactExposureSourceRegionSha256BothAdjacent": sha256(post_region[0].encode()).hexdigest(),
    "exposures": exposures, "printedMasterFitOffsetAngstrom": offset,
    "masterFitDoesNotCopyFittedOffsetToLineListInAdjacentSource": True,
    "externalLineModelNotRefitInAdjacentSource": True,
    "reportedVelocitySpectralScale": float(doppler),
    "nominalDoubletCentersAfterVelocityAngstrom": (lines * doppler).tolist(),
    "a826CentralChannelAngstrom": center, "kernelResults": numerics,
    "idealBinIsDetectorProfileDiagnostic": True, "historicalFittedFluxRecovered": False,
    "scientificClosures": 0, "nativeExecutions": 0,
}
with output.open("x", encoding="utf-8", newline="\n") as f:
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False), file=f)
