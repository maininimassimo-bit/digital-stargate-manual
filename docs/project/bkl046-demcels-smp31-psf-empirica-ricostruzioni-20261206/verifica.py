"""Test reciprocal empirical PSF matching on the actual SMP31 restorations."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from astropy import units as u
import numpy as np


ROOT = Path(__file__).parent.parent
NATIVE = ROOT / "BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206"
EMPIRICAL = ROOT / "BKL046-DeMCELS-SMP31-PSF-empirica-20261206"
PINS = {
    "nativeCode":"619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c",
    "nativeReport":"d3770944b4311f9144d6de31fbc603e53f7bfb417aadad129ee73ea9a724c1a7",
    "empiricalCode":"a779c92753f5c9d5a1e433e5ed18cb8e5024b6ce7a282683566c06447fb986d1",
    "empiricalReport":"2f956bb4143170d1b51c4cb184167852003c782cbbeefdf509f5aef68c2f184f",
}
FRAME_MARKER = '        stamp=mask["load_short"](DETECTORS,rows[name],1,lambda _d,_r:frame)'
CASE_MARKER = '            cases.append({"long":name,"independent30SecondTemplate":short,'
TRAIN_HOOK = '        if name == C or name in longs:\n            fit_stellar_psfs(name, frame, sel, train, holdout, psf)\n'
CASE_HOOK = """            observe(name, short, target, fit_data, valid, c, cp, east, north, mask["project_template"],
                    mask["SOURCE"], restored["intensity"], proxy_value, support)
"""
METRICS = ("scaledRmsOverReference","shapeOnlyRmsOverReference","signedFluxDifferenceOverReference")


def read(path,key):
    value = path.read_bytes()
    if sha256(value).hexdigest() != PINS[key]:
        raise ValueError(f"{path.name}: fingerprint differs")
    return value


def scope(path,source):
    frame = {"__name__":"pinned_code","__file__":str(path)}
    exec(compile(source,str(path),"exec"),frame)
    return frame


def reduce(rows):
    outcome = {}
    for m in METRICS:
        values = {v:np.array([r[v][m] for r in rows]) for v in ("gaussian","empirical")}
        absolute = {v:abs(a) for v,a in values.items()}
        changes = absolute["empirical"] - absolute["gaussian"]
        outcome[m] = dict(
            comparisons=len(changes), empiricalLowerAbsoluteError=int(np.sum(changes<0)),
            gaussianMedianAbsoluteError=float(np.median(absolute["gaussian"])),
            empiricalMedianAbsoluteError=float(np.median(absolute["empirical"])),
            medianPairedChangeInAbsoluteError=float(np.median(changes)),
        )
    return outcome


def run():
    native_code = NATIVE / "verifica.py"
    source = read(native_code,"nativeCode").decode("utf-8")
    oracle = json.loads(read(NATIVE / "riscontro.json","nativeReport"))
    short_control = json.loads(read(EMPIRICAL / "riscontro.json","empiricalReport"))
    assert short_control["summary"]["nebula"]["shapeOnlyRmsOverReference"]["empiricalImproves"] == 6
    empiric = scope(EMPIRICAL / "verifica.py",read(EMPIRICAL / "verifica.py","empiricalCode"))
    projection = empiric["GRID"]
    assert source.count(FRAME_MARKER) == source.count(CASE_MARKER) == 1
    historical = {(c["long"],c["independent30SecondTemplate"]):c["radii"] for c in oracle["cases"]}
    by_source = {}
    kernels = {}
    diagnostics = {}
    observations = []
    compared_stars = {}

    def fit_stellar_psfs(name, frame, sources, train, holdout, psf):
        a,dq,wcs,_ = frame
        masked = np.where(dq==0,a,np.nan)
        stamps, excluded = {},{}
        for sid,p in sorted(sources):
            try:
                model = psf["width"](masked,wcs,p,0)
                c = wcs.pixel_to_world(*model["centroidXY"])
                stamps[sid] = empiric["sample"](frame,c)
            except ValueError as exc:
                excluded[sid] = str(exc)
        kernels[name], d = empiric["kernels"]([stamps[s] for s in sorted(train & stamps.keys())])
        by_source[name] = {sid:stamps[sid] for sid in sorted(holdout & stamps.keys())}
        diagnostics[name] = d | {"excluded":excluded}

    def observe(long, short, target, fit_data, valid, ref, cp, east, north, project, point,
                restored, gaussian_reference, support):
        expected = historical[(long,short)]
        for row,w in zip(expected,target["weights"],strict=True):
            inside = (w>0)&support
            measured = (w[inside]@restored[inside])/(w[inside]@gaussian_reference[inside])-1
            assert abs(float(measured)-row["filled"]["fractionalDifference"])<1e-12
        sky = point.spherical_offsets_by(projection[0]*u.arcsec,projection[1]*u.arcsec)
        anchor_sky = sky.spherical_offsets_by(-east*u.arcsec,-north*u.arcsec)
        a = project({"sky":sky},target | {"intensity":fit_data,"valid":valid})
        b, b_ok = project({"sky":anchor_sky},ref)
        proxy = oracle["proxy"]
        comparison = empiric["compare_short"]
        b_scaled = (b*cp,b_ok)
        result = comparison(a,b_scaled,kernels[long],kernels[proxy],1)
        if long not in compared_stars:
            stellar = {}
            rejected = {}
            for sid in sorted(by_source[long].keys() & by_source[proxy].keys()):
                try:
                    c,d = by_source[proxy][sid]
                    stellar[sid] = comparison(by_source[long][sid],(c*cp,d),kernels[long],kernels[proxy],1)
                except ValueError as exc:
                    rejected[sid] = str(exc)
            assert len(stellar) >= 2
            compared_stars[long] = dict(heldStars=stellar,rejected=rejected)
        observations.append(dict(long=long,short=short,metrics=result))

    modified = source.replace(FRAME_MARKER,TRAIN_HOOK+FRAME_MARKER).replace(CASE_MARKER,CASE_HOOK+CASE_MARKER)
    native = scope(native_code,modified)
    native.update(fit_stellar_psfs=fit_stellar_psfs,observe=observe)
    ran = native["run"]()
    assert len(observations) == len(ran["cases"]) == 17 and len(compared_stars) == 8
    groups = sorted(compared_stars)
    by_long = {}
    for l in groups:
        rs = [p["metrics"] for p in observations if p["long"]==l]
        by_long[l] = reduce(rs)
    results = dict(restoredNebulae=reduce([r["metrics"] for r in observations]),
                   heldStars=reduce([d for v in compared_stars.values() for d in v["heldStars"].values()]),
                   perLong=by_long)
    return dict(schema="BKL046_SMP31_EMPIRICAL_PSF_FINAL_COMPARISON_REAL_RESTORATIONS_V1",
                evidence=PINS,maskingAndNativeGaussianTemplateFillFixed=True,referencePose=oracle["proxy"],
                empiricalKernelFitsExcludeHeldStars=True,identicalFiniteEvaluationSupportAcrossModelFamilies=True,
                usesReciprocalConvolution=True,archivedApertureSumsReproduced=51,
                sourceLongExposures=8, sourceRestorationPairs=17,
                empiricalTemplateFillQualified=False, sameLongExposureTruthAvailable=False,
                scientificClosure=False,kernelAudit=diagnostics,summary=results,
                stellarComparison=compared_stars,cases=observations)


if __name__=="__main__":
    result=run()
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")

