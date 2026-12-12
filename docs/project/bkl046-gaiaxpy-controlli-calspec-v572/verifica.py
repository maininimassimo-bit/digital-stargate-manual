import argparse
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys

parser = argparse.ArgumentParser()
parser.add_argument("--site", type=Path, required=True)
args = parser.parse_args()
here = Path(__file__).parent
config = (here / "protocollo.json").read_bytes()
plan = json.loads(config)
sys.path.insert(0, str(args.site.resolve()))


def offline(event, data):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.gethostbyname"}:
        raise RuntimeError("Unexpected network attempt")


def verify(name, pin):
    path = here/name
    if sha256(path.read_bytes()).hexdigest() != pin:
        raise ValueError(f"Pin differs: {name}")
    return path


sys.addaudithook(offline)
import gaiaxpy
import numpy as np
from astropy.io import fits

Path(gaiaxpy.__file__).resolve().relative_to(args.site.resolve())
if version("gaiaxpy") != plan["gaiaxpy"]:
    raise ValueError("Unexpected GaiaXPy version")


def integrate(weights_grid, lo, hi):
    if not (weights_grid[0] <= lo < hi <= weights_grid[-1]):
        raise ValueError("Spectrum does not cover bin")
    grid = np.r_[lo, weights_grid[(weights_grid > lo) & (weights_grid < hi)], hi]
    idx = np.clip(np.searchsorted(weights_grid, grid, side="right")-1, 0, len(weights_grid)-2)
    fraction = (grid-weights_grid[idx])/(weights_grid[idx+1]-weights_grid[idx])
    step = np.diff(grid)
    trap = np.r_[step[0], step[:-1]+step[1:], step[-1]]/2
    total = np.bincount(idx, trap*(1-fraction), minlength=len(weights_grid))
    total += np.bincount(idx+1, trap*fraction, minlength=len(weights_grid))
    np.testing.assert_allclose(total.sum(), hi-lo, rtol=1e-14)
    return total


def reldiff(left, right):
    return float((left-right)/right)


results = {}
for star, spec in sorted(plan["targets"].items()):
    entry = verify(spec["csv"], spec["csvSha256"])
    ref = verify(spec["reference"], spec["referenceSha256"])
    dataframe, wave = gaiaxpy.calibrate(entry, release="dr3", with_correlation=True,
                                       save_file=False, disable_info=True)
    if dataframe.shape != (1, 4) or wave.shape != (343,):
        raise ValueError("Unexpected DR3 calibrated shape")
    row = dataframe.iloc[0]
    if str(int(row["source_id"])) != spec["sourceId"]:
        raise ValueError("Gaia identity differs")
    factor = plan["gaiaToFlamFactor"]
    flux, error = (row[k].astype(np.float64)*factor for k in ("flux", "flux_error"))
    packed = np.asarray(row["correlation"])
    ii, jj = np.tril_indices(len(wave), k=-1)
    if len(packed) != len(ii) or np.any(~np.isfinite(packed)) or np.any(error <= 0):
        raise ValueError("Incomplete Gaia covariance")
    corr = np.eye(len(wave))
    corr[ii, jj] = corr[jj, ii] = packed
    cov = corr * np.outer(error, error)
    with fits.open(ref, memmap=False) as image:
        columns = image[1].columns
        if columns["WAVELENGTH"].unit.lower() not in ("angstrom","angstroms") or columns["FLUX"].unit.lower() != "flam":
            raise ValueError("Unexpected CALSPEC units")
        cwave = np.asarray(image[1].data["WAVELENGTH"], dtype=float)/10
        cflux = np.asarray(image[1].data["FLUX"], dtype=float)
    if not (np.all(np.diff(wave) > 0) and np.all(np.diff(cwave) > 0)):
        raise ValueError("Nonmonotonic grid")
    rows = []
    for lo, hi in plan["binsNm"]:
        w_gaia = integrate(wave, lo, hi)
        w_calspec = integrate(cwave, lo, hi)
        g, c = float(w_gaia @ flux), float(w_calspec @ cflux)
        var_full = float(w_gaia @ cov @ w_gaia)
        var_diag = float((w_gaia*error) @ (w_gaia*error))
        if min(g, c, var_full, var_diag) <= 0 or not np.isfinite((g,c,var_full,var_diag)).all():
            raise ValueError("Nonpositive flux or variance")
        rows.append({"bandNm": [lo, hi], "gaiaRelativeToCalspec": reldiff(g, c),
                     "gaiaFormalFullSigmaFraction": float(np.sqrt(var_full)/g),
                     "gaiaFormalFullOverDiagonalSigma": float(np.sqrt(var_full/var_diag))})
    results[star] = {"bins": rows, "calibrationRole": "CALSPEC_ANCHOR_FOR_GAIA_SPSS_SCALE"}
print(json.dumps({"schema": plan["schema"], "protocolSha256": sha256(config).hexdigest(),
                  "nativeCalls": 0, "scientificClosures": 0, "independentHoldoutStars": 0,
                  "gaiaxpy": version("gaiaxpy"), "results": results}, indent=2, sort_keys=True, allow_nan=False))
