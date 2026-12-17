"""Compare the frozen Gaia/NGSL cohort through STScI WFC3 UVIS responses."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
import types
from zipfile import ZipFile


PLAN_SHA = "c62ed02aab398b91c74c2b4d9de23036a94c12d0fb0544a2763435b22a729c66"
SELECTION_SHA = "8a19aa293f5e39a5defec52971ac957355c2b9eeed13194c5e7bcdca02c92150"
HST_SHA = "cd516e610666148956534ce321acfeb1f2e4d77932103152373956ef814aac47"
GAIA_HELPER_SHA = "7baa5a41864ca9ed701fa48e51846e1584829e81f67d02762bd88894bd1b5396"


def checked(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def quadrature(lo, hi, *knots):
    points = np.unique(np.concatenate(([lo, hi], *(x[(x > lo) & (x < hi)] for x in knots))))
    half = np.diff(points) / 2
    mid = points[:-1] + half
    x = (mid[:, None] + half[:, None] * np.array([-1, 1]) / np.sqrt(3)).ravel()
    return x, np.repeat(half, 2)


def weight_area(wave, transmission, lo, hi):
    x, w = quadrature(lo, hi, wave)
    return float(w @ (x * np.interp(x, wave, transmission, left=0, right=0)))


def projected(wave, flux, tw, transmission, lo, hi):
    if not wave[0] <= lo < hi <= wave[-1]:
        raise ValueError("Spectrum does not cover required interval")
    x, w = quadrature(lo, hi, wave, tw)
    active = np.interp(x, tw, transmission, left=0, right=0) > 0
    x, w = x[active], w[active]
    value = w @ (x * np.interp(x, tw, transmission) * np.interp(x, wave, flux))
    if not np.isfinite(value) or value <= 0:
        raise ValueError("Invalid projected flux")
    return float(value)


def describe(items):
    values = np.asarray(list(items))
    return dict(medianAbsoluteResidual=float(np.median(np.abs(values))),
                maxAbsoluteResidual=float(np.max(np.abs(values))))


def analyze(args, plan, helper):
    records = json.loads(checked(args.gaia / "riscontro-coefficienti.json", helper.COHORT_SHA))["targets"]
    refs = {r["gaiaEdr3SourceId"]: r for r in json.loads(
        checked(args.ngsl / "riscontro.json", SELECTION_SHA))["selected"]}
    if len(records) != 9 or len({r["sourceId"] for r in records}) != 9:
        raise ValueError("Unexpected Gaia cohort")
    entries = [pd.read_csv(io.BytesIO(checked(args.gaia / r["csv"], r["csvSha256"]))) for r in records]
    data = pd.concat(entries, ignore_index=True)
    lo, hi = plan["comparisonRangeNm"]
    default_wave, default = helper.spectra(data)
    dense_grid = np.linspace(lo, hi, round((hi-lo)/plan["denseStepNm"])+1)
    dense_wave, dense = helper.spectra(data, dense_grid)
    curves = {}
    filter_receipts = []
    with ZipFile(io.BytesIO(checked(args.uvis, plan["archiveSha256"]))) as uv:
        for chip in plan["chips"]:
            for name in plan["filters"]:
                member = f"wfc3_{chip}_{name}.txt"
                raw = uv.read(member)
                angstrom, throughput = np.loadtxt(io.BytesIO(raw)).T
                wave = angstrom / 10
                if not (np.all(np.diff(wave) > 0) and np.all(np.isfinite(throughput))
                        and np.all((throughput >= 0) & (throughput <= 1))):
                    raise ValueError(f"Invalid filter samples: {member}")
                full = weight_area(wave, throughput, wave[0], wave[-1])
                clipped = weight_area(wave, throughput, lo, hi)
                if not 0 < clipped <= full * (1+1e-13):
                    raise ValueError(f"Invalid coverage: {member}")
                filter_receipts.append(dict(
                    chip=chip, filter=name, member=member, samples=len(wave),
                    sha256=hashlib.sha256(raw).hexdigest(),
                    photonKernelFractionOutsideComparisonRange=max(0.0, 1-clipped/full),
                ))
                curves[chip,name] = wave, throughput

    results = []
    with ZipFile(io.BytesIO(checked(args.ngsl / "ngsl-v2.zip", HST_SHA))) as z:
        for row in records:
            source = row["sourceId"]
            ref = refs[source]
            raw = z.read(ref["member"])
            if hashlib.sha256(raw).hexdigest() != ref["hstSha256"] or row["target"] != ref["target"]:
                raise ValueError("STIS identity differs")
            with fits.open(io.BytesIO(raw), memmap=False) as image:
                table = image[1]
                if (image[0].header["DATAQUAL"].lower() != "good"
                        or table.columns["WAVELENGTH"].unit.lower() != "angstroms"
                        or table.columns["FLUX"].unit.lower() != "flam"):
                    raise ValueError("Unexpected NGSL table")
                wave = np.asarray(table.data["WAVELENGTH"], dtype=float) / 10.0
                flux = np.asarray(table.data["FLUX"], dtype=float)
            if np.any(np.diff(wave) <= 0):
                raise ValueError("Nonmonotonic STIS spectrum")
            bands = {}
            colors = []
            for (chip, name), (tw, transmission) in curves.items():
                ref_integral = projected(wave, flux, tw, transmission, lo, hi)
                old = projected(default_wave, default[source]*100, tw, transmission, lo, hi)
                new = projected(dense_wave, dense[source]*100, tw, transmission, lo, hi)
                bands[chip,name] = dict(chip=chip, filter=name, denseGaiaRelativeToStis=new/ref_integral-1,
                                        denseRelativeToDefaultGaia=new/old-1)
            for chip in plan["chips"]:
                reference = 1+bands[chip,"f656n"]["denseGaiaRelativeToStis"]
                for name in ("f502n", "f673n"):
                    colors.append(dict(chip=chip, numerator=name, denominator="f656n",
                                       denseGaiaRelativeToStis=(1+bands[chip,name]["denseGaiaRelativeToStis"])/reference-1))
            results.append(dict(sourceId=source, target=row["target"], bands=list(bands.values()), colors=colors))

    band_summary = []
    color_summary = []
    for chip, name in curves:
        rows = [b for target in results for b in target["bands"] if (b["chip"],b["filter"]) == (chip,name)]
        band_summary.append(dict(chip=chip, filter=name, **describe(b["denseGaiaRelativeToStis"] for b in rows),
                                 maxAbsDenseVsDefault=max(abs(b["denseRelativeToDefaultGaia"]) for b in rows)))
        if name != "f656n":
            pairs = [(r, b) for r in results for b in r["colors"]
                     if (b["chip"],b["numerator"]) == (chip,name)]
            worst = max(pairs, key=lambda x: abs(x[1]["denseGaiaRelativeToStis"]))[0]["target"]
            color_summary.append(dict(chip=chip, numerator=name, worstTarget=worst,
                                      **describe(b["denseGaiaRelativeToStis"] for _, b in pairs)))
    return dict(schema=plan["schema"], planSha256=PLAN_SHA, comparisonRangeNm=[lo,hi],
                sourceCount=len(results), filterReceipts=filter_receipts, bandSummary=band_summary,
                colorSummary=color_summary, targets=results, absoluteCalibrationValidated=False,
                scientificClosures=0, pixInsightExecutions=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("site", "gaia", "ngsl", "uvis", "gaia-helper", "wheel"):
        parser.add_argument("--" + arg, type=Path, required=True)
    args = parser.parse_args()
    plan = json.loads(checked(Path(__file__).with_name("protocollo.json"), PLAN_SHA))
    helper = types.ModuleType("frozen_gaia_helper")
    exec(compile(checked(args.gaia_helper, GAIA_HELPER_SHA), str(args.gaia_helper), "exec"), helper.__dict__)
    files = helper.verify_package(args.wheel, args.site)
    sys.path.insert(0, str(args.site.resolve()))
    sys.addaudithook(helper.offline)
    import gaiaxpy
    import numpy as np
    import pandas as pd
    from astropy.io import fits
    if gaiaxpy.__version__ != "2.2.0":
        raise ValueError("Unexpected GaiaXPy version")
    Path(gaiaxpy.__file__).resolve().relative_to(args.site.resolve())
    helper.np, helper.gaiaxpy = np, gaiaxpy
    result = analyze(args, plan, helper)
    result["packageFilesVerified"] = files
    print(json.dumps(result, indent=2, allow_nan=False))