import argparse
import ast
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys

parser = argparse.ArgumentParser()
for name in ("site", "input", "reference", "lock", "output-dir"):
    parser.add_argument("--"+name, type=Path, required=True)
args = parser.parse_args()
here = Path(__file__).parent
config_bytes = (here / "protocollo.json").read_bytes()
config = json.loads(config_bytes)


def verify(path, pin):
    if sha256(path.read_bytes()).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")


verify(args.input, config["inputZipSha256"])
verify(args.reference, config["referenceNpzSha256"])
verify(args.lock, config["dependencyLockSha256"])
site = args.site.resolve()
sys.path.insert(0, str(site))

def offline(event, data):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.gethostbyname"}:
        raise RuntimeError("Unexpected network attempt")

sys.addaudithook(offline)
import gaiaxpy
import numpy as np
from astropy.io import fits

Path(gaiaxpy.__file__).resolve().relative_to(site)
if version("gaiaxpy") != config["gaiaxpy"] or version("hdfs") != "2.7.3":
    raise ValueError("Unexpected installed versions")
for stem, pin in config["expectedModulePins"].items():
    verify(site / "gaiaxpy" / "spectrum" / (stem + ".py"), pin)
args.output_dir.mkdir()
frame, wave = gaiaxpy.calibrate(args.input.resolve(), release="dr3", with_correlation=True,
    output_path=args.output_dir.resolve(), output_file="dr3-calibration",
    output_format="fits", save_file=True, disable_info=True)
no_corr_frame, no_corr_wave = gaiaxpy.calibrate(args.input.resolve(), release="dr3",
    with_correlation=False, save_file=False, disable_info=True)
if frame.shape != (1, 4) or no_corr_frame.shape != (1, 3) or wave.shape != (343,):
    raise ValueError("Unexpected API schema")
row = frame.iloc[0]
plain = no_corr_frame.iloc[0]
flux, error, packed = (np.asarray(row[key]) for key in ("flux", "flux_error", "correlation"))
for left, right in ((wave, no_corr_wave), (flux, plain["flux"]), (error, plain["flux_error"])):
    np.testing.assert_array_equal(left, right)
if not (np.all(np.isfinite(flux)) and np.all(np.isfinite(error))
        and np.all(error > 0) and np.all(np.isfinite(packed))):
    raise ValueError("Nonfinite or nonpositive output")
i, j = np.tril_indices(wave.size, k=-1)
if len(packed) != len(i):
    raise ValueError("Unexpected triangle encoding")
corr = np.eye(wave.size)
corr[i, j] = corr[j, i] = packed
cov = corr * np.outer(error.astype(np.float64), error.astype(np.float64))
eigen = np.linalg.eigvalsh(corr)
if np.max(np.abs(packed)) > 1+1e-12 or eigen[0] < -1e-8:
    raise ValueError("Returned packed data are incompatible with PSD")
np.testing.assert_allclose(cov.diagonal(), error.astype(np.float64)**2, rtol=1e-15, atol=0)
with fits.open(args.output_dir / "dr3-calibration.fits") as hdus:
    table = hdus[1]
    fits_flux, fits_error, fits_corr = (table.data[col][0] for col in ("flux", "flux_error", "correlation"))
    if table.data["source_id"][0] != row["source_id"]:
        raise ValueError("FITS source differs")
    for left, right in ((fits_flux, flux), (fits_corr, packed), (fits_error, error.astype(fits_error.dtype)),
                        (ast.literal_eval(table.header["SAMPLING"]), wave)):
        np.testing.assert_array_equal(left, right)
    fits_error_max_rel = float(np.max(np.abs(fits_error.astype(np.float64)-error) / error))
    fits_formats = list(table.columns.formats)

with np.load(args.reference, allow_pickle=False) as archived:
    np.testing.assert_array_equal(wave, archived["gridNm"])
    ref_cov = archived["conditionalCovariance"]
    diff = cov-ref_cov
    norm_relative = float(np.linalg.norm(diff)/np.linalg.norm(ref_cov))
    flux_norm_relative = float(np.linalg.norm(flux-archived["predictedFlux"])/np.linalg.norm(archived["predictedFlux"]))
    err_norm_relative = float(np.linalg.norm(error-archived["predictedError"])/np.linalg.norm(archived["predictedError"]))
    esa_flux_norm_relative = float(np.linalg.norm(flux-archived["ESAFlux"])/np.linalg.norm(archived["ESAFlux"]))
print(json.dumps({
    "schema": config["schema"], "protocolSha256": sha256(config_bytes).hexdigest(),
    "gaiaxpy": version("gaiaxpy"), "hdfs": version("hdfs"), "numpy": np.__version__,
    "samples": int(wave.size), "packedCorrelations": len(packed),
    "apiFitsReadbackMatched": True, "fitsFormats": fits_formats,
    "fitsErrorMaxRelativeRounding": fits_error_max_rel,
    "publicApiWithWithoutCorrelationMatchesFluxAndErrors": True,
    "maxAbsoluteCorrelation": float(np.max(np.abs(packed))),
    "minCorrelationEigenvalue": float(eigen[0]),
    "correlationModesAboveRelative1e10": int(np.count_nonzero(eigen > eigen[-1]*1e-10)),
    "relativeFrobeniusDifferenceFromArchivedConditional": norm_relative,
    "fluxRelativeL2DifferenceFromArchivedConditional": flux_norm_relative,
    "errorRelativeL2DifferenceFromArchivedConditional": err_norm_relative,
    "fluxRelativeL2DifferenceFromArchivedESASamples": esa_flux_norm_relative,
    "noNetworkCallsAllowedByRuntimeAudit": True, "basisIdentityIndependentlyEstablished": False,
    "scienceCases": 1, "scientificClosures": 0, "nativeCalls": 0,
}, indent=2, sort_keys=True, allow_nan=False))
