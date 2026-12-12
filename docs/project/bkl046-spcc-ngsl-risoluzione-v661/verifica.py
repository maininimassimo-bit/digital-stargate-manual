"""Reproject the frozen STIS spectra through illustrative Gaussian responses."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
import types
from zipfile import ZipFile


PLAN_SHA = "65369103646fc4360d9fe45f347a0007fb9817cce31ee6f8ca1134deea9bbbef"
SELECTION_SHA = "8a19aa293f5e39a5defec52971ac957355c2b9eeed13194c5e7bcdca02c92150"
HST_SHA = "cd516e610666148956534ce321acfeb1f2e4d77932103152373956ef814aac47"
HELPER_SHA = "9cedacef5e611eb1beb0188a2cd5ea4ceb77393ee18dc7a841914f0d18638a84"


def checked(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def offline(event, _):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.gethostbyname"}:
        raise RuntimeError("Unexpected network attempt")


def native_flux(wave, flux, low, high, photon_weights):
    weights = photon_weights(wave, low, high)
    mask = weights != 0
    return float(weights[mask] @ flux[mask])


def gaussian_flux(wave, spectrum, low, high, resolving_power, order):
    """Integrate photon-weighted convolved FLAM by quadrature in the input wavelength."""
    sigma = (high + low) / (2 * resolving_power * np.sqrt(8 * np.log(2)))
    start, stop = low - 8*sigma, high + 8*sigma
    if not wave[0] <= start < stop <= wave[-1]:
        raise ValueError("STIS coverage insufficient for finite integration support")
    edges = np.r_[start, wave[(wave > start) & (wave < stop)], stop]
    width = np.diff(edges) / 2
    nodes, gauss_weights = np.polynomial.legendre.leggauss(order)
    x = (edges[:-1] + width)[:, None] + width[:, None]*nodes
    left, right = (low-x)/sigma, (high-x)/sigma
    # Positive-tail CDF differences are evaluated through reflection.
    probability = np.where(left > 0, ndtr(-left) - ndtr(-right), ndtr(right) - ndtr(left))
    first_moment = np.exp(-0.5*left*left) - np.exp(-0.5*right*right)
    kernel = x*probability + sigma*first_moment/np.sqrt(2*np.pi)
    measure = width[:, None]*gauss_weights*kernel
    expected = (high-low)*(high+low)/2
    if abs(measure.sum()/expected-1) > 1e-11:
        raise ValueError("Constant spectrum integral not conserved")
    flux = np.interp(x.ravel(), wave, spectrum).reshape(x.shape)
    value = float(np.sum(measure*flux))
    if not np.isfinite(value) or value <= 0:
        raise ValueError("Invalid convolved flux")
    return value


def case_metrics(values, field):
    absvals = np.abs([row[field] for row in values])
    return {"medianAbsoluteResidual": float(np.median(absvals)), "maxAbsoluteResidual": float(max(absvals))}


def analyze(args, plan, photon_weights):
    prior = json.loads(checked(args.prior, plan["priorComparisonSha256"]))
    refs = {r["gaiaEdr3SourceId"]: r for r in json.loads(
        checked(args.ngsl / "riscontro.json", SELECTION_SHA))["selected"]}
    if len(prior["targets"]) != 9 or len({t["sourceId"] for t in prior["targets"]}) != 9:
        raise ValueError("Prior cohort differs")

    records, checks, convergence = [], [], []
    with ZipFile(io.BytesIO(checked(args.ngsl / "ngsl-v2.zip", HST_SHA))) as z:
        for target in prior["targets"]:
            ref = refs[target["sourceId"]]
            source = z.read(ref["member"])
            if hashlib.sha256(source).hexdigest() != ref["hstSha256"] or ref["target"] != target["target"]:
                raise ValueError("STIS target or hash differs")
            with fits.open(io.BytesIO(source), memmap=False) as image:
                table = image[1]
                if (image[0].header["DATAQUAL"].lower() != "good"
                        or table.columns["WAVELENGTH"].unit.lower() != "angstroms"
                        or table.columns["FLUX"].unit.lower() != "flam"):
                    raise ValueError("Unexpected NGSL data quality or units")
                wave = np.asarray(table.data["WAVELENGTH"], dtype=float) / 10
                flux = np.asarray(table.data["FLUX"], dtype=float)
            if not np.all(np.diff(wave) > 0):
                raise ValueError("STIS wavelength grid is not increasing")
            integrals, band_rows = {}, []
            for band in target["bands"]:
                center, width = band["centerNm"], band["widthNm"]
                low, high = center-width/2, center+width/2
                stis = native_flux(wave, flux, low, high, photon_weights)
                if stis <= 0 or not np.isfinite(stis):
                    raise ValueError("Invalid native STIS flux")
                gaia = stis*(1+band["gaiaRelativeToNgsl"])
                values = {"native": stis}
                band_rows.append(dict(centerNm=center, widthNm=width, profile="native",
                                      residual=band["gaiaRelativeToNgsl"]))
                for profile in plan["profiles"]:
                    name = profile["name"]
                    resolving_power = profile["bp" if center == 500.7 else "rp"]
                    coarse = gaussian_flux(wave, flux, low, high, resolving_power, 4)
                    fine = gaussian_flux(wave, flux, low, high, resolving_power, 8)
                    convergence.append(abs(coarse/fine-1))
                    values[name] = fine
                    band_rows.append(dict(centerNm=center, widthNm=width, profile=name,
                                          residual=gaia/fine-1))
                integrals[center, width] = gaia, values

            names = ["native", *(profile["name"] for profile in plan["profiles"])]
            colors = []
            for color in target["colors"]:
                center, width = color["numeratorCenterNm"], color["widthNm"]
                num, stis_num = integrals[center, width]
                den, stis_den = integrals[color["denominatorCenterNm"], width]
                for name in names:
                    residual = (num/den)/(stis_num[name]/stis_den[name])-1
                    if name == "native":
                        checks.append(abs(residual-color["colorResidual"]))
                    colors.append(dict(numeratorCenterNm=center, widthNm=width,
                                       profile=name, residual=residual))
            records.append(dict(target=target["target"], sourceId=target["sourceId"],
                                bands=band_rows, colors=colors))

    if len(checks) != 36 or max(checks) > 2e-14 or len(convergence) != 162 or max(convergence) > 1e-9:
        raise ValueError("Prior replay or quadrature convergence differs")
    rows = []
    for center, width in ((500.7, 3), (500.7, 9), (672.4, 3), (672.4, 9)):
        baseline = {r["sourceId"]: s["residual"] for r in records for s in r["colors"]
                    if (s["numeratorCenterNm"], s["widthNm"], s["profile"]) == (center, width, "native")}
        for name in names:
            vals = [(r, s) for r in records for s in r["colors"]
                    if (s["numeratorCenterNm"], s["widthNm"], s["profile"]) == (center, width, name)]
            worst = max(vals, key=lambda pair: abs(pair[1]["residual"]))
            rows.append(dict(numeratorCenterNm=center, widthNm=width, profile=name,
                             **case_metrics([s for _, s in vals], "residual"),
                             worstTarget=worst[0]["target"],
                             targetsImproved=sum(abs(s["residual"]) < abs(baseline[r["sourceId"]])
                                                 for r, s in vals)))
    return dict(schema=plan["schema"], planSha256=PLAN_SHA, sources=9,
                priorColorReplays=len(checks), maxPriorColorReplayError=max(checks),
                smoothingConvergenceChecks=len(convergence), maxSmoothingRelativeDifference=max(convergence),
                colorSummary=rows, targets=records, effectiveGaiaKernelMeasured=False,
                calibrationHoldoutEstablished=False, scientificClosures=0, pixInsightExecutions=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("site", "ngsl", "prior", "photon-helper"):
        parser.add_argument("--" + arg, type=Path, required=True)
    args = parser.parse_args()
    plan = json.loads(checked(Path(__file__).with_name("protocollo.json"), PLAN_SHA))
    sys.path.insert(0, str(args.site.resolve()))
    sys.addaudithook(offline)
    import numpy as np
    from astropy.io import fits
    from scipy.special import ndtr
    helper = types.ModuleType("frozen_photon_helper")
    exec(compile(checked(args.photon_helper, HELPER_SHA), str(args.photon_helper), "exec"), helper.__dict__)
    helper.np = np
    print(json.dumps(analyze(args, plan, helper.photon_weights), indent=2, allow_nan=False))