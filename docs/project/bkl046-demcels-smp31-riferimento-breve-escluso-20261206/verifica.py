"""Test SMP31 spatial coherence after replacing the single long proxy with held-out short images."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from astropy import units as u
import numpy as np


ROOT = Path(__file__).parent.parent
NATIVE = ROOT / "BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206"
COHERENCE = ROOT / "BKL046-DeMCELS-SMP31-coerenza-residui-20261206"
PINS = {
    "nativeCode": "619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c",
    "nativeReport": "d3770944b4311f9144d6de31fbc603e53f7bfb417aadad129ee73ea9a724c1a7",
    "coherenceCode": "69be9f9f2730130132fab5d0ff1bb47bad1c4468d06ef7efc61492f53e24e140",
    "coherenceReport": "15a334134c3333be9d28745b1fbfcc5f2b219b094c0339d10e43e52977dfa285",
}
MARKER = '            cases.append({"long":name,"independent30SecondTemplate":short,'
HOOK = """            observe(name, short, target, restored["intensity"], proxy_value, support,
                    cp, common_var, east, north, c, wing["broaden"], g["kernel"],
                    mask["project_template"], mask["SOURCE"], refs, measurements,
                    stars, train, holdout, align["estimate"])
"""


def pinned(path, key):
    value = path.read_bytes()
    if sha256(value).hexdigest() != PINS[key]:
        raise ValueError(f"{path.name}: fingerprint differs")
    return value


def namespace(path, source):
    context = {"__name__":"pinned_code","__file__":str(path)}
    exec(compile(source,str(path),"exec"),context)
    return context


def run():
    code = NATIVE / "verifica.py"
    source = pinned(code,"nativeCode").decode("utf-8")
    oracle = json.loads(pinned(NATIVE / "riscontro.json","nativeReport"))
    prior = json.loads(pinned(COHERENCE / "riscontro.json","coherenceReport"))
    assert prior["evidenceSha256"] == PINS["nativeReport"] and prior["longFrames"] == 8
    comparison = namespace(COHERENCE / "verifica.py",
                           pinned(COHERENCE / "verifica.py","coherenceCode"))["comparison"]
    assert source.count(MARKER) == 1
    original = {(c["long"],c["independent30SecondTemplate"]):c["radii"] for c in oracle["cases"]}
    by_long = {c["long"] for c in oracle["cases"]}
    used = {l:{s for k,s in original if k == l} for l in by_long}
    fits = {}
    recovered = {}
    target_var = None

    def observe(long, short, target, restored, proxy, support, cp, variance, east, north, grid,
                broaden, kernel, project, point, shorts, measured, target_stars, train, held, estimate):
        nonlocal target_var
        for w, row in zip(target["weights"],original[(long,short)],strict=True):
            valid = support & (w > 0)
            s = (w[valid] @ restored[valid]) / (w[valid] @ proxy[valid]) - 1
            assert abs(float(s) - row["filled"]["fractionalDifference"]) < 1e-12
        if target_var is None:
            v = max(p["fwhmArcsec"]**2/(8*np.log(2)) for p in oracle["proxyCalibrations"])
            target_var = max(v, max(np.linalg.eigvalsh(measured[s][2])[-1] for s in shorts)) + .015
        sky = grid["sky"].spherical_offsets_by(east*u.arcsec,north*u.arcsec)
        mapped_grid = grid | {"sky":sky}
        added = (target_var-variance)*np.eye(2)

        def mapped(data):
            filtered,_ = broaden(target | {"intensity":data/cp,"valid":support}, added, kernel, point)
            return project(mapped_grid,filtered)

        if long not in fits:
            ref590 = mapped(proxy)
            references, excluded, provenance = [], {}, []
            for name in sorted(shorts - used[long]):
                stamp, select, cov, _, _ = measured[name]
                try:
                    fit = estimate(select, target_stars, train, held)
                except ValueError as exc:
                    excluded[name] = str(exc)
                    continue
                se,sn = fit["shiftEastNorthArcsec"]
                scales = fit["photometry"][0]
                anchor_sky = sky.spherical_offsets_by(-se*u.arcsec,-sn*u.arcsec)
                smooth,_ = broaden(stamp,target_var*np.eye(2)-cov,kernel,point)
                values, valid = project(grid | {"sky":anchor_sky},smooth)
                references.append((values*scales["scale"]/cp,valid))
                provenance.append(dict(short=name, shortToLongScale=scales["scale"],
                                       shortToLongShiftEastNorthArcsec=[se,sn]))
            fits[long] = dict(ref590=ref590, grid=grid, provenance=provenance,
                              excluded=excluded, listed=sorted(shorts - used[long]), count=len(references))
            if references:
                fits[long]["shortMean"] = (np.mean([p[0] for p in references],axis=0),
                                           np.logical_and.reduce([p[1] for p in references]))
        group = recovered.setdefault(long,{})
        assert short not in group
        group[short] = mapped(restored)

    context = namespace(code,source.replace(MARKER,HOOK+MARKER))
    context["observe"] = observe
    report = context["run"]()
    assert len(report["cases"]) == sum(map(len,recovered.values())) == 17 and fits.keys() == recovered.keys()
    eligible = sorted(l for l,v in fits.items() if v["count"] >= 2)
    if len(eligible) < 3:
        raise ValueError("Fewer than three long observations with at least two held-out references")
    grid = fits[eligible[0]]["grid"]
    support = grid["valid"].copy()
    old_residuals, short_residuals, reference_differences = [], [], []
    for long in eligible:
        fit = fits[long]
        restored = list(recovered[long].values())
        r = np.mean([x[0] for x in restored],axis=0)
        ref590, ok590 = fit["ref590"]
        refshort, okshort = fit["shortMean"]
        support &= ok590 & okshort & np.logical_and.reduce([x[1] for x in restored])
        old_residuals.append(r-ref590)
        short_residuals.append(r-refshort)
        reference_differences.append(refshort-ref590)
    vectors = {k:np.stack(v) for k,v in (("versus590",old_residuals),("versusHeldOutShort",short_residuals),
                                        ("referenceDifferences",reference_differences))}
    assert np.max(np.abs(vectors["versus590"]-vectors["versusHeldOutShort"]-vectors["referenceDifferences"])) < 1e-8
    metrics = {k:dict(raw=comparison(v,support,grid,eligible,False),
                      afterRemovingRadialMeans=comparison(v,support,grid,eligible,True)) for k,v in vectors.items()}
    paired = []
    for i,long in enumerate(eligible):
        cols = dict()
        for radius,weights in zip((1.5,2.5,3.5),grid["weights"],strict=True):
            keep = support & (weights > 0)
            w = weights[keep]
            a = vectors["versus590"][i,keep]*np.sqrt(w)
            b = vectors["versusHeldOutShort"][i,keep]*np.sqrt(w)
            diff = vectors["referenceDifferences"][i,keep]*np.sqrt(w)
            cols[str(radius)] = dict(
                rmsHeldOutShortOver590=float(np.linalg.norm(b)/np.linalg.norm(a)),
                residualCosineBetweenReferences=float((a@b)/(np.linalg.norm(a)*np.linalg.norm(b))),
                rmsReferenceDifferenceOver590Residual=float(np.linalg.norm(diff)/np.linalg.norm(a)),
            )
        paired.append(dict(long=long,apertures=cols))
    choices = [dict(long=l,restorationTemplates=sorted(used[l]),referenceCandidates=fits[l]["listed"],
                    referenceImages=fits[l]["provenance"],excludedReferences=fits[l]["excluded"],
                    eligibleForReferenceComparison=l in eligible) for l in sorted(fits)]
    return dict(schema="BKL046_SMP31_HELD_OUT_SHORT_REFERENCE_SPATIAL_CONTROL_V1",
                evidence=PINS, originalApertureSumsReproduced=51,
                commonCircularFwhmArcsec=float(np.sqrt(8*np.log(2)*target_var)), longFramesCompared=len(eligible),
                pairsReuseSomeShortImagesBetweenLongFrames=True, shortReferencesDisjointFromSameLongRestoration=True,
                reference590DefinesGridButPixelsExcludedFromShortReference=True,
                alternateReferenceNative800SecondTruth=False, absoluteLinearityQualified=False,
                scientificClosure=False, choices=choices, metrics=metrics, paired=paired)


if __name__ == "__main__":
    result = run()
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")

