"""Measure narrow rectangular-band residuals on the frozen Gaia XP/NGSL cohort."""
import argparse
import hashlib
from importlib.metadata import version
import io
import json
from pathlib import Path
import sys
import types
import zipfile


PLAN_SHA = "2a6eb7b9dc0394cc15e645df7931f1320e5de88fb97be174bfa45427b93226b5"
COVERAGE_SHA = "34776fa36a9c408a4ec4f6d583e4bbe1de4bbe8ec93a25449dcb0a6d723380aa"
INGRESS_SHA = "77886a9db548ee8c532c32037ed1ff26477623cec98459c767b585c96822ed8e"
SEL_SHA = "8a19aa293f5e39a5defec52971ac957355c2b9eeed13194c5e7bcdca02c92150"
HST_SHA = "cd516e610666148956534ce321acfeb1f2e4d77932103152373956ef814aac47"
API_PINS_SHA = "e71f91e0bc77aaE0e35889f019ab664c9ae5d8c3350822f99e99b75bb1c55287".lower()


def read(path, pin):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def pinned_helper(path, pin, name):
    module = types.ModuleType(name)
    exec(compile(read(path, pin), str(path), "exec"), module.__dict__)
    return module


def offline(event, _):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.gethostbyname"}:
        raise RuntimeError("Unexpected network attempt")


def summarize(items, key):
    vals = np.abs([item[key] for item in items])
    return {"medianAbsoluteResidual": float(np.median(vals)), "maxAbsoluteResidual": float(max(vals))}


def analyze(args, plan, energy, photon):
    broad = json.loads(read(args.gaia / "riscontro-confronto-ngsl.json", COVERAGE_SHA))
    entries = json.loads(read(args.gaia / "riscontro-coefficienti.json", INGRESS_SHA))["targets"]
    refs = {r["gaiaEdr3SourceId"]: r for r in json.loads(
        read(args.ngsl / "riscontro.json", SEL_SHA))["selected"]}
    old_by_id = {r["sourceId"]: r for r in broad["targets"]}
    ids = {e["sourceId"] for e in entries}
    if len(entries) != len(ids) or ids != set(old_by_id) or len(ids) != plan["sources"]:
        raise ValueError("Frozen cohort differs")
    api = json.loads(read(args.api_pins, API_PINS_SHA))
    for module, pin in api["expectedModulePins"].items():
        read(args.site / "gaiaxpy" / "spectrum" / (module + ".py"), pin)

    results = []
    errors = []
    with zipfile.ZipFile(io.BytesIO(read(args.ngsl / "ngsl-v2.zip", HST_SHA))) as hst:
        for record in entries:
            source = record["sourceId"]
            ref, old = refs[source], old_by_id[source]
            if record["target"] != ref["target"] or old["target"] != ref["target"]:
                raise ValueError("Association differs")
            csv = args.gaia / record["csv"]
            read(csv, record["csvSha256"])
            frame, wave = gaiaxpy.calibrate(csv, release="dr3", with_correlation=True,
                                             save_file=False, disable_info=True)
            row = frame.iloc[0]
            if frame.shape != (1, 4) or len(wave) != 343 or str(int(row["source_id"])) != source:
                raise ValueError("Unexpected Gaia row")
            flux = np.asarray(row["flux"]) * 100.0
            error = np.asarray(row["flux_error"]) * 100.0
            ti, tj = np.tril_indices(len(wave), k=-1)
            packed = np.asarray(row["correlation"])
            if packed.shape != ti.shape or not np.all(np.isfinite(packed) & (np.abs(packed) <= 1+1e-12)):
                raise ValueError("Invalid Gaia correlation")
            corr = np.eye(len(wave))
            corr[ti, tj] = corr[tj, ti] = packed
            covariance = corr * np.outer(error, error)

            data = hst.read(ref["member"])
            if hashlib.sha256(data).hexdigest() != ref["hstSha256"]:
                raise ValueError("NGSL member digest differs")
            with fits.open(io.BytesIO(data), memmap=False) as image:
                table = image[1]
                if (image[0].header["DATAQUAL"].lower() != "good"
                        or table.columns["WAVELENGTH"].unit.lower() != "angstroms"
                        or any(table.columns[k].unit.lower() != "flam" for k in ("FLUX", "STATERR"))):
                    raise ValueError("Unexpected NGSL units or data quality")
                h_wave = np.asarray(table.data["WAVELENGTH"], dtype=float) / 10.0
                h_flux = np.asarray(table.data["FLUX"], dtype=float)
            if not (np.all(np.diff(wave) > 0) and np.all(np.diff(h_wave) > 0)):
                raise ValueError("Nonmonotonic grid")

            def flux_in(weights, spectrum):
                mask = weights != 0
                value = float(weights[mask] @ spectrum[mask])
                if not np.isfinite(value) or value <= 0:
                    raise ValueError("Invalid band flux")
                return value

            for bin_ in old["bins"]:
                lo, hi = bin_["bandNm"]
                g = flux_in(energy(np, wave, lo, hi), flux)
                h = flux_in(energy(np, h_wave, lo, hi), h_flux)
                errors.append(abs((g-h)/h - bin_["gaiaRelativeToNgsl"]))
            bands, colors = [], []
            for width in plan["widthsNm"]:
                projected = {}
                for center in plan["bandCentersNm"]:
                    lo, hi = center-width/2, center+width/2
                    g_weights = photon(wave, lo, hi)
                    g = flux_in(g_weights, flux)
                    h = flux_in(photon(h_wave, lo, hi), h_flux)
                    projected[center] = (g, h, g_weights)
                    bands.append(dict(
                        centerNm=center, widthNm=width, gaiaRelativeToNgsl=g/h-1,
                        gaiaFormalSigmaFraction=float(np.sqrt(g_weights @ covariance @ g_weights)/g),
                    ))
                for center in (500.7, 672.4):
                    g, h, weights = projected[center]
                    gr, hr, reference_weights = projected[656.3]
                    p = weights/g - reference_weights/gr
                    colors.append(dict(
                        numeratorCenterNm=center, denominatorCenterNm=656.3, widthNm=width,
                        colorResidual=(g/gr)/(h/hr)-1,
                        gaiaFormalLogColorSigma=float(np.sqrt(p @ covariance @ p)),
                    ))
            results.append(dict(sourceId=source, target=ref["target"], bands=bands, colors=colors))

    if len(errors) != 54 or max(errors) > 1e-12:
        raise ValueError("Broad-band replay differs from v575")
    bands = []
    colors = []
    for width in plan["widthsNm"]:
        for center in plan["bandCentersNm"]:
            cases = [b for target in results for b in target["bands"]
                     if b["centerNm"] == center and b["widthNm"] == width]
            bands.append(dict(centerNm=center, widthNm=width, **summarize(cases, "gaiaRelativeToNgsl")))
        for center in (500.7, 672.4):
            cases = [b for target in results for b in target["colors"]
                     if b["numeratorCenterNm"] == center and b["widthNm"] == width]
            colors.append(dict(numeratorCenterNm=center, widthNm=width, **summarize(cases, "colorResidual")))
    return dict(schema=plan["schema"], planSha256=PLAN_SHA, gaiaXPy=version("gaiaxpy"),
                broadHistoricalReplayCount=len(errors), broadMaxAbsoluteReplayError=max(errors),
                calibrationHoldoutEstablished=False, hstResolutionMatched=False,
                crossBandGaiaCovarianceMeasured=False, scienceClosures=0, pixInsightExecutions=0,
                bandSummary=bands, colorSummary=colors, targets=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("site", "gaia", "ngsl", "api-pins", "photon-helper"):
        parser.add_argument("--" + arg, type=Path, required=True)
    args = parser.parse_args()
    plan = json.loads(read(Path(__file__).with_name("protocollo.json"), PLAN_SHA))
    sys.path.insert(0, str(args.site.resolve()))
    sys.addaudithook(offline)
    import gaiaxpy
    import numpy as np
    from astropy.io import fits
    Path(gaiaxpy.__file__).resolve().relative_to(args.site.resolve())
    if version("gaiaxpy") != plan["gaiaxpy"]:
        raise ValueError("Unexpected GaiaXPy version")
    energy = pinned_helper(args.gaia / "confronta-ngsl.py",
                           "1fa84c5d42d85c2d9c7be26faa3fb264acdb19e0370d49bd8ffef8124121eca6", "energy")
    photon = pinned_helper(args.photon_helper,
                           "9cedacef5e611eb1beb0188a2cd5ea4ceb77393ee18dc7a841914f0d18638a84", "photon")
    photon.np = np
    print(json.dumps(analyze(args, plan, energy.weights, photon.photon_weights), indent=2, allow_nan=False))