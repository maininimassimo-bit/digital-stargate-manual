"""Compare the historical correlation witness with a frozen GaiaXPy FITS row."""
import argparse
import ast
import hashlib
import io
import json
from pathlib import Path
import sys


N = 343
FITS_SHA = "8835f73a05baae33ea5665bcd71c0554e33ea66b093424969c9d8681733dc0a5"
REFERENCE_SHA = "8c169c67b5220423de33c46475568d6942e3cc2d9a0e56669bf9fd7ecd11637f"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, expected):
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError(f"Hash mismatch: {path.name}")
    return data


def fits_header(data, offset):
    values = {}
    for pos in range(offset, len(data), 80):
        key = data[pos:pos + 8].decode("ascii").strip()
        if key == "END":
            return values, ((pos + 80 + 2879) // 2880) * 2880
        if key == "CONTINUE" and values.get("SAMPLING", "").endswith("&"):
            fragment = data[pos + 10:pos + 80].decode("ascii").strip().split("'")[1]
            values["SAMPLING"] = values["SAMPLING"][:-1] + fragment
        if data[pos + 8:pos + 10] == b"= ":
            value = data[pos + 10:pos + 80].decode("ascii").strip()
            if value.startswith("'"):
                value = value.split("'")[1].rstrip()
            elif value[:1] == "[":
                value = value.split(" / ", 1)[0].strip()
            else:
                value = value.split("/", 1)[0].strip()
            if key in values:
                raise ValueError(f"Duplicate FITS keyword: {key}")
            values[key] = value
    raise ValueError("Missing FITS END")


def read_frozen_fits(data):
    primary, offset = fits_header(data, 0)
    table, offset = fits_header(data, offset)
    required = dict(XTENSION="BINTABLE", BITPIX="8", NAXIS="2", NAXIS1="473348",
                    NAXIS2="1", PCOUNT="0", GCOUNT="1", TFIELDS="4",
                    TTYPE1="source_id", TFORM1="K", TTYPE2="flux", TFORM2="343D",
                    TTYPE3="flux_error", TFORM3="343E", TTYPE4="correlation", TFORM4="58653D")
    if primary["NAXIS"] != "0" or any(table[k] != v for k, v in required.items()):
        raise ValueError("Unexpected frozen FITS layout")
    row_dtype = [("source", ">i8"), ("flux", ">f8", N), ("sigma", ">f4", N),
                 ("packed", ">f8", N * (N - 1) // 2)]
    row = np.frombuffer(data, dtype=row_dtype, count=1, offset=offset)[0]
    return np.asarray(ast.literal_eval(table["SAMPLING"])), row


def correlations(matrix):
    sigma = np.sqrt(np.diag(matrix))
    if not np.all(np.isfinite(sigma) & (sigma > 0)):
        raise ValueError("Nonpositive covariance diagonals")
    return matrix / np.outer(sigma, sigma)


def unpack(packed):
    i, j = np.tril_indices(N, k=-1)
    result = np.eye(N)
    result[i, j] = result[j, i] = packed
    return result


def normalized_distance(observed, expected):
    return float(np.linalg.norm(observed - expected) / np.linalg.norm(expected))


def variance(weights, covariance):
    return float(weights @ covariance @ weights)


def analyze(fits_bytes, ref_bytes, certificate):
    wave, row = read_frozen_fits(fits_bytes)
    with np.load(io.BytesIO(ref_bytes), allow_pickle=False) as archive:
        np.testing.assert_array_equal(wave, archive["gridNm"])
        formal = archive["conditionalCovariance"]
        legacy = correlations(archive["pinnedSourceCovariance"])
    observations = certificate["witnesses"]
    frozen, = (item for item in observations if item["case"] == "candidate343")
    weights = np.asarray(frozen["unitVector"])
    np.testing.assert_allclose(weights @ weights, 1, atol=1e-14, rtol=0)
    old_corr = unpack(legacy[np.tril_indices(N, k=-1)])
    fit_corr = unpack(row["packed"])
    reference_corr = correlations(formal)
    old_form = variance(weights, old_corr)
    new_form = variance(weights, fit_corr)
    np.testing.assert_allclose(old_form, frozen["negativeQuadraticForm"], rtol=1e-12, atol=0)
    if not old_form < 0 < new_form:
        raise ValueError("Did not recover opposite signs on the frozen witness")

    sigma = row["sigma"].astype(np.float64)
    fit_cov = fit_corr * np.outer(sigma, sigma)
    delta = normalized_distance(fit_cov, formal)
    scale = sigma / np.sqrt(formal.diagonal())
    quant_error = float(np.max(np.abs(scale - 1)))
    np.testing.assert_allclose(fit_corr, reference_corr, rtol=0, atol=1e-13)
    np.testing.assert_allclose(fit_cov, formal * np.outer(scale, scale), rtol=0,
                               atol=np.max(np.abs(formal)) * 1e-13)
    np.testing.assert_array_equal(fit_cov.diagonal(), sigma**2)
    if not delta <= 2 * quant_error + quant_error**2 + 1e-13:
        raise ValueError("Covariance residual exceeds the sigma-rounding envelope")

    bands = []
    for lo, hi in ((400, 500), (500, 600), (600, 700), (700, 800), (800, 900), (900, 950)):
        ids = np.flatnonzero((lo <= wave) & (wave <= hi))
        if wave[ids[0]] != lo or wave[ids[-1]] != hi:
            raise ValueError("Unexpected integration band endpoints")
        w = np.zeros(N)
        steps = np.diff(wave[ids]) / 2.0
        w[ids[:-1]] += steps
        w[ids[1:]] += steps
        ratio = (variance(w, fit_cov) / variance(w, formal)) ** 0.5
        bands.append(dict(nm=[lo, hi], fitsSigmaRelativeDifference=ratio - 1))
    return dict(
        schema="BKL046-GaiaXP-frozen-FITS-covariance-v658",
        samples=N, fitsSha256=FITS_SHA, referenceSha256=REFERENCE_SHA,
        legacyQuadraticForm=old_form, fitsQuadraticForm=new_form,
        conditionalQuadraticForm=variance(weights, reference_corr),
        fitsCovarianceRelativeFrobeniusDifference=delta, fitsSigmaMaxRelativeRounding=quant_error,
        maxAbsLegacyCorrelationAsymmetry=float(np.max(np.abs(legacy - legacy.T))),
        maxAbsFitsCorrelationDifferenceFromConditional=float(np.max(np.abs(fit_corr - reference_corr))),
        bands=bands, historicalSourceOnly=True, scientificClosures=0, pixInsightExecutions=0,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("site", "fits", "reference", "certificate"):
        parser.add_argument("--" + arg, type=Path, required=True)
    parser.add_argument("--certificate-sha256", required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.site.resolve()))
    import numpy as np
    if np.__version__ != "2.3.5":
        raise ValueError("Unexpected NumPy version")
    result = analyze(checked(args.fits, FITS_SHA), checked(args.reference, REFERENCE_SHA),
                     json.loads(checked(args.certificate, args.certificate_sha256)))
    result["certificateSha256"] = args.certificate_sha256
    print(json.dumps(result, indent=2, allow_nan=False))