"""Inject emission in real MUSE spaxels, then rerun the aperture measurement."""
import hashlib
import io
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.io import fits
import numpy as np
from scipy.ndimage import maximum_filter, median_filter, minimum_filter


PINS = {
    "misura.py": "981243a5f9515042697dc0993fd3737aa3af444536b0a8a514ac7fdcc3ef8adf",
    "piano-misura.json": "e3e0bc58fb78472febf18d122738198c5b5390c960cf0ff7238b856ed1a0eae0",
    "profili": "d43b829331a2895fd759bcf5a00a3b919d785049a4c7b16a4ffc426edcf39f11",
    "riscontro-compatto.json": "d5098e943f0c309b37a997550f141985b6b40c296a2ba44ed56cfd29591820c7",
    "residuo.py": "02b8b1829a3895d93d8ce1672ac1b6fa0df5b1f8bb2112f5743a5746996caf34",
    "piano.json": "298cf4ec4488ac0e33676c5d4e2d0060ac2cc91a3186924ca6fb1dc466016461",
    "finestra": "aa81e64bce20aaecb77147bdcf5fbc658e53b5c49d332008893932e80af63ce7",
    "separazione": "4a21026fbb7c648aefc342064f5f04aef1dfd7c3e9781766247264fc30a54883",
    "intervalli.json": "26c38f420c9fe4d28c2fd071adc38bb774a598880802a61cddad5e8396b1d72e",
    "registra.py": "9509334988f2df9a1903766f818024a7f9b349c04d18b1d55ecf182be0c30752",
}
FLUXES = (0, 100, 300, 1000, 3000, 10000, 30000, 45000, 60000)
FWHM = 3.2


def pinned(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"{path}: inconsistent SHA-256")
    return raw


def inputs(root):
    p = root/"BKL046-NGC1850-MUSE-Hbeta-profili-617-20261205"
    q = root/"BKL046-NGC1850-MUSE-Hbeta-residuo-stretto-20261205"
    acq = root/"BKL046-NGC1850-MUSE-Hbeta-controlli-HST-20261205"
    reg = root/"BKL046-SPCC-NGC1850-MUSE-registrazione-v683"/"registra.py"
    paths = {name: p/name for name in ("misura.py", "piano-misura.json")}
    paths.update({name: q/name for name in ("residuo.py", "piano.json", "riscontro-compatto.json")})
    paths.update({"profili": p/"riscontro.json", "intervalli.json": acq/"intervalli.json",
                  "finestra": acq/"piano.json", "registra.py": reg,
                  "separazione": root/"BKL046-NGC1850-MUSE-Hbeta-separazione-HST-20261205"/"riscontro.json"})
    values = {key:pinned(path, PINS[key]) for key, path in paths.items()}
    extractor, narrow = (runpy.run_path(str(paths[key])) for key in ("misura.py", "residuo.py"))
    helper = dict(__name__="fixed_registration", np=np, minimum_filter=minimum_filter,
                  median_filter=median_filter, maximum_filter=maximum_filter)
    exec(compile(values["registra.py"], "frozen-registration", "exec"), helper)
    metadata = {k:json.loads(v) for k,v in values.items() if not k.endswith(".py")}
    return acq, metadata, extractor["profile"], narrow, helper["peaks"]


def measure_visit(role, ff, metadata, extract, narrow, peaks, by_role, measured, controls, old):
    data = ff["DATA"].data.astype(float)
    stat = ff["STAT"].data.astype(float)
    hdr = ff["DATA"].header
    assert hdr["CTYPE3"] == "AWAV"
    wave = hdr["CRVAL3"]+(np.arange(data.shape[0])+1-hdr["CRPIX3"])*hdr["CD3_3"]
    plan = metadata["piano.json"]
    target = plan["sourceId"]
    report = by_role[role]
    assert np.array_equal(wave, report["wavelengthAirAngstrom"])
    windows = metadata["finestra"]["spectralWindowsAirAngstrom"]
    masks = {key:(wave>=lo)&(wave<=hi) for key,(lo,hi) in windows.items()}
    continuum = masks["continuumBlue"] | masks["continuumRed"]
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",message="All-NaN slice encountered",category=RuntimeWarning)
        observed = peaks(np.nanmedian(data[continuum], axis=0))[:,1:]
    center = np.array(report["targets"][target]["predictedXY"])
    scale = report["registration"]["scaleArcsecPerPixel"]
    deblend, = [v for v in metadata["separazione"]["observations"] if v["role"] == role]
    shapes = [r for r in deblend["cases"] if r["model"]=="target_plus_three_HST_neighbours"
              and r["nearestRadialDeltaArcsec"] == 0 and r["status"]=="MEASURED"]
    psfs = (min(shapes, key=lambda r:r["fwhmArcsec"]), max(shapes, key=lambda r:r["fwhmArcsec"]))
    profile_cases = []
    center_wave = plan["approximateAirLineCenterAngstrom"]
    spectral = np.exp(-4*np.log(2)*((wave-center_wave)/FWHM)**2)
    spectral /= spectral.sum()*np.median(np.diff(wave))
    settings = metadata["piano-misura.json"]
    xx, yy = map(round, center)
    y, x = np.mgrid[yy-11:yy+12,xx-11:xx+12]
    view = np.s_[:,yy-11:yy+12,xx-11:xx+12]
    original = data[view].copy()

    for label, psf in zip(("narrowSpatial", "wideSpatial"), psfs, strict=True):
        cx, cy = center + psf["centroidShiftPixel"]
        alpha = (psf["fwhmArcsec"]/scale)/(2*np.sqrt(2**(1/psf["beta"])-1))
        wide_y, wide_x = np.mgrid[yy-60:yy+61,xx-60:xx+61]

        def moffat(x, y):
            return (1+((x-cx)**2+(y-cy)**2)/alpha**2)**(-psf["beta"])

        spatial = moffat(x,y)/moffat(wide_x,wide_y).sum()
        assert .98 < spatial.sum() <= 1
        kernel = spectral[:,None,None]*spatial
        for amplitude in FLUXES:
            data[view] = original + amplitude*kernel
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore",message="All-NaN slice encountered",category=RuntimeWarning)
                rows = extract(data,stat,wave,center,observed,masks,settings)
            assert len(rows)==4 and all(row["status"]=="MEASURED" for row in rows)
            for row in rows:
                design = row["aperturePixel"],tuple(row["annulusPixel"])
                original_profile = measured[role][target][design]
                if amplitude == 0:
                    assert np.array_equal(np.array(row["normalizedProfile"]),original_profile, equal_nan=True)
                template = np.median([measured[role][i][design] for i in controls],axis=0)
                fit = narrow["tests"](wave,np.array(row["normalizedProfile"]),template,plan,{})
                for value in fit:
                    key = (role, *design, value["narrowCenterDeltaAngstrom"],
                           value["narrowFwhmAngstrom"],value["coreConstant"])
                    result = value["signedNarrowResidualAngstrom"]
                    if amplitude == 0:
                        assert old[key] == result
                    profile_cases.append(dict(psf=label, spatialFwhmArcsec=psf["fwhmArcsec"],
                        spatialModelFractionInStamp=float(spatial.sum()), injectedIntegratedNativeUnits=amplitude,
                        aperturePixel=design[0],annulusPixel=list(design[1]), coreConstant=value["coreConstant"],
                        templateFwhmAngstrom=value["narrowFwhmAngstrom"], templateCenterOffsetAngstrom=value["narrowCenterDeltaAngstrom"],
                        residualAngstrom=result, recoveredIncrementAngstrom=result-old[key]))
    return dict(role=role,dataBunit=hdr["BUNIT"],spectralFwhmAngstrom=FWHM, cases=profile_cases)


def main(root, output):
    acq, metadata, extract, narrow, peaks = inputs(root)
    target=metadata["piano.json"]["sourceId"]
    by_role, measured, controls = narrow["select_profiles"](metadata["profili"],target)
    old = {(r["role"],r["aperturePixel"],tuple(r["annulusPixel"]),r["narrowCenterDeltaAngstrom"],
            r["narrowFwhmAngstrom"],r["coreConstant"]):r["signedNarrowResidualAngstrom"]
           for r in metadata["riscontro-compatto.json"]["cases"] if r["sourceId"] == target and r["mode"] == "aperture"}
    assert len(old)==144
    results = []
    for role in ("earlier","later"):
        row = metadata["intervalli.json"][role]
        with fits.open(io.BytesIO(pinned(acq/row["name"],row["sha256"]))) as ff:
            results.append(measure_visit(role,ff,metadata,extract,narrow,peaks,by_role,measured,controls,old))
    out = dict(schema="BKL046_MUSE_HBETA_CUBE_INJECTION_617_V1",pins=PINS,
               cubePins={r:metadata["intervalli.json"][r]["sha256"] for r in ("earlier","later")},
               distinctBaselineFitsReproduced=len(old), statHeldFixed=True, additionalNoiseDrawn=False,
               lineFluxLimitQualified=False, results=results)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(out,f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
