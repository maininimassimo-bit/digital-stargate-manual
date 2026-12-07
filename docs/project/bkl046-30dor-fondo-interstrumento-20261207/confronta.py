"""Refit matched annular backgrounds on real fixed 30 Dor HST and DeMCELS pixels."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).parent
runtime, scipy, archive, output = map(Path, sys.argv[1:])
pins = {
    "protocol": "3dca8f135652b78ce9f1f0a7dca1048f36dec456f1fa7974a2d23afa76ea49f5",
    "loader": "e9037d1dd953711bd0b11db7938c48c0d7d7715db62d0fbf3a58d786994f1982",
    "baseline": "1761c5b9ea40bc9f73bb40305060e684bb674f9c404cf9746425b0c0b30026cc",
}


def pinned(path, key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pins[key]:
        raise ValueError(f"{key} digest differs")
    return raw


protocol = json.loads(pinned(root / "protocollo.json", "protocol"))
bank = archive / "BKL046-30Dor-tre-strumenti-supporto-20261203"
loader = bank / "confronta.py"
baseline = pinned(bank / "confronto.json", "baseline")
source = pinned(loader, "loader").decode("utf-8-sig")
target = "                    item[\"fullyMatched\"].append(row)"
if source.count(target) != 1:
    raise ValueError("Unexpected hook boundary")
hook = """                    if row["passes"] and width == 0:
                        compare_background(np, wx.reshape(rad.shape), wy.reshape(rad.shape), ring,
                            use_signal, limited, workmaps, pc_names, tiles, (a,b), row, patch, radius,
                            p["minimumCommonFraction"], p["skyAnnulusArcsec"][1])
"""
measurements = []


def compare_background(np, x, y, ring, aperture, common, images, wfpc, tiles, wfc3, prior, patch, radius,
                       minimum, scale):
    groups = {"WFPC2": wfpc, "WFC3": wfc3, "DeMCELS": tiles}
    names = (*wfpc, *wfc3, *tiles)
    quadrants = {
        "negativeXNegativeY": (x<0)&(y<0),
        "negativeXPositiveY": (x<0)&(y>=0),
        "positiveXNegativeY": (x>=0)&(y<0),
        "positiveXPositiveY": (x>=0)&(y>=0),
    }
    design = np.stack((np.ones(x.shape), x/scale, y/scale), axis=-1)
    full = ring & common
    anchor = np.asarray([.7,1.3,-.4])
    cases = {}
    for case, omission in (("none", np.zeros(ring.shape,dtype=bool)), *quadrants.items()):
        geometry = ring & ~omission
        fit = geometry & common
        check = full & omission
        fraction = float(fit.sum()/geometry.sum())
        row = dict(fitSamples=int(fit.sum()), fitSupport=fraction, verificationSamples=int(check.sum()))
        cases[case] = row
        if fraction < minimum:
            row["state"] = "INSUFFICIENT_SUPPORT"
            continue
        training = design[fit]
        _, sigma, _ = np.linalg.svd(training,full_matrices=False)
        if np.linalg.matrix_rank(training) != training.shape[1]:
            row["state"] = "SINGULAR"
            continue
        row.update(state="MEASURED", designCondition=float(sigma[0]/sigma[-1]), methods={})
        for method in protocol["background"]:
            contrasts, omitted_errors = {}, {}
            for name in names:
                image = images[name]
                samples = image[fit]
                if method == "constantMedian":
                    coeff = np.asarray([np.median(samples), 0., 0.])
                else:
                    coeff = np.linalg.lstsq(training,samples,rcond=None)[0]
                    coeff_injected = np.linalg.lstsq(training,samples+training@anchor,rcond=None)[0]
                    test = ((image[aperture]+design[aperture]@anchor)
                            - design[aperture]@coeff_injected).mean()
                    real = (image[aperture]-design[aperture]@coeff).mean()
                    np.testing.assert_allclose(test,real,atol=5e-10,rtol=0)
                contrast = float(image[aperture].mean() - (design[aperture]@coeff).mean())
                if case=="none" and method=="constantMedian":
                    np.testing.assert_allclose(contrast,prior["contrasts"][name],atol=5e-12,rtol=0)
                contrasts[name] = contrast
                omitted_errors[name] = float(np.median(image[check]-design[check]@coeff)) if check.any() else None
            row["methods"][method] = dict(contrasts=contrasts, medianOmittedResidual=omitted_errors,
                previousHstPositiveDecamNegative=all(contrasts[x]>0 for x in (*wfpc,*wfc3))
                    and all(contrasts[x]<0 for x in tiles))
    measurements.append(dict(pixel=patch["musePixel"],radius=radius,groups=groups,
                             apertureSamples=int(aperture.sum()), cases=cases))


context = {"__file__":str(loader),"compare_background":compare_background}
exec(compile(source.replace(target,hook+target), str(loader), "exec"), context)
saved = sys.argv
with TemporaryDirectory(dir=root,prefix="paired-replay-") as work, redirect_stdout(StringIO()):
    try:
        sys.argv = [str(loader),work,str(runtime),str(scipy),str(archive)]
        context["main"]()
    finally:
        sys.argv = saved
    if (Path(work)/"confronto.json").read_bytes() != baseline:
        raise ValueError("Complete original common-support replay differs")
if len(measurements) != 22 or {tuple(row["pixel"]) for row in measurements} != {(224,288)}:
    raise ValueError("Accepted cohort changed")
result = dict(schema="BKL046_30DOR_CROSS_INSTRUMENT_BACKGROUND_RESULT_V1", pins=pins,
              entirePreviousCommonSupportReportReplayed=True, affinePlaneInjectionInvarianceVerified=True,
              matchedCases=measurements, nativeExecutions=0, scientificClosures=0, psfMatchingPerformed=False)
with output.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")