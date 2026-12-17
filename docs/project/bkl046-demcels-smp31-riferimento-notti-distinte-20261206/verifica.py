"""Compare the SMP31 590-second core with three disjoint nightly short-exposure groups."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

from astropy import units as u
import numpy as np


ROOT = Path(__file__).parent.parent
NATIVE = ROOT / "BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206"
COHERENCE = ROOT / "BKL046-DeMCELS-SMP31-coerenza-residui-20261206"
HELD = ROOT / "BKL046-DeMCELS-SMP31-riferimento-breve-escluso-20261206"
PINS = {
    "nativeCode": "619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c",
    "coherenceCode": "69be9f9f2730130132FAB5D0FF1BB47BAD1C4468D06EF7EFC61492F53E24E140".lower(),
    "heldResult": "6bb807b6e64fdb84876fbc0eb272fc1efe41499f23c4ef787685c365269e4cce",
}

GROUPS = {
    "2019-01-08": ("c4d_190108_045542","c4d_190108_045847"),
    "2019-01-09": ("c4d_190109_050035","c4d_190109_050240"),
    "2020-02-17": ("c4d_200217_045222","c4d_200217_045523"),
}


def pinned(path,key):
    value = path.read_bytes()
    if sha256(value).hexdigest() != PINS[key]:
        raise ValueError(f"{path.name}: fingerprint differs")
    return value


def scope(path,key):
    ctx = {"__name__":"pinned_code","__file__":str(path)}
    exec(compile(pinned(path,key),str(path),"exec"),ctx)
    return ctx


def run():
    native = scope(NATIVE / "verifica.py","nativeCode")
    compare = scope(COHERENCE / "verifica.py","coherenceCode")["comparison"]
    held = json.loads(pinned(HELD / "riscontro.json","heldResult"))
    assert held["reference590DefinesGridButPixelsExcludedFromShortReference"] and held["longFramesCompared"] == 8
    control,align,wing,calcode,psf,k,photo,mask = (native["program"](x) for x in
        ("control","align","wing","calibrationCode","psf","gaussian","photometry","mask"))
    cal = json.loads(native["read"]("calibration")[1])
    points = calcode["candidates"](native["read"]("catalog")[1])
    train,held_stars = set(cal["trainingSourceIds"]),set(cal["holdoutSourceIds"])
    assert not train & held_stars
    rows = {r["observation"]:r for r in json.loads(native["read"]("detectors")[1])["observations"]}
    shorts = [s for group in GROUPS.values() for s in group]
    assert len(set(shorts)) == 6 and set(shorts) == {s["observation"] for s in cal["shortExposures"]}
    proxy = native["C"]
    stamps,stars,cov = {},{},{}
    for name in (proxy,*shorts):
        frame = photo["prepare"](native["DETECTORS"],rows[name])
        stars[name] = align["stars_measure"](frame,points,photo,psf)
        cov[name],_ = control["widths"](frame,points,train,psf)
        stamps[name] = mask["load_short"](native["DETECTORS"],rows[name],1,lambda _d,_r:frame)
    variance = max(np.linalg.eigvalsh(c)[-1] for c in cov.values()) + .015
    common = {name:wing["broaden"](stamp,variance*np.eye(2)-cov[name],k["kernel"],mask["SOURCE"])[0]
              for name,stamp in stamps.items()}
    dst = common[proxy]
    support = dst["valid"].copy()
    fits, views = {},{}
    for short in shorts:
        fit = align["estimate"](stars[short],stars[proxy],train,held_stars)
        east,north = fit["shiftEastNorthArcsec"]
        shift = dst["sky"].spherical_offsets_by(-east*u.arcsec,-north*u.arcsec)
        value, valid = mask["project_template"](dst | {"sky":shift},common[short])
        scales = [r["scale"] for r in fit["photometry"]]
        fits[short] = dict(scales=scales,shiftEastNorthArcsec=[east,north],
                           holdoutFractionalResiduals=[r["holdoutFractionalResiduals"] for r in fit["photometry"]])
        support &= valid
        views[short] = value

    metrics = {}
    for i, ap in enumerate((2.5,3.5)):
        nightly = {date: np.mean([views[s]*fits[s]["scales"][i] for s in frames],axis=0)
                   for date,frames in GROUPS.items()}
        nights = list(nightly)
        ref = dst["intensity"]
        maps = np.stack([nightly[d]-ref for d in nights])
        raw_coherence = compare(maps,support,dst,nights,False)
        centered_coherence = compare(maps,support,dst,nights,True)
        rows_for_scale = {}
        for radius,weights in zip((1.5,2.5,3.5),dst["weights"],strict=True):
            use = support & (weights > 0)
            w = weights[use]
            ref_flux = float(w @ ref[use])
            ref_norm = float(np.linalg.norm(np.sqrt(w)*ref[use]))
            assert min(ref_flux,ref_norm) > 0
            by_night = {}
            for d in nights:
                delta = (nightly[d]-ref)[use]
                by_night[d] = dict(signedFluxDifferenceOver590=float(w @ delta)/ref_flux,
                                   absolutePixelDifferenceOver590=float(w @ np.abs(delta))/ref_flux,
                                   rmsRelativeTo590Signal=float(np.linalg.norm(np.sqrt(w)*delta))/ref_norm)
            pairs = []
            for a,b in combinations(nights,2):
                direct = (nightly[a]-nightly[b])[use]
                pairs.append(dict(nights=[a,b],
                                  absolutePixelDifferenceOver590=float(w @ np.abs(direct))/ref_flux,
                                  rmsRelativeTo590Signal=float(np.linalg.norm(np.sqrt(w)*direct))/ref_norm))
            rows_for_scale[str(radius)] = dict(shortOver590=by_night,shortNightPairs=pairs,
                                               residualCoherence=raw_coherence[str(radius)],
                                               afterRemovingRadialMeans=centered_coherence[str(radius)])
        metrics[str(ap)] = rows_for_scale
    return dict(schema="BKL046_SMP31_DISJOINT_NIGHTS_590S_REFERENCE_CONTROL_V1",pins=PINS,
                commonCircularFwhmArcsec=float(np.sqrt(8*np.log(2)*variance)),
                usedNativeNebularFluxToFit=False, shortGroupsAssignDisjointPixelsByExposure=True,
                groups=GROUPS, sharedLongReference=proxy, fits=fits, metricsByScaleAperture=metrics,
                absoluteLinearityQualified=False, scientificClosure=False)


if __name__ == "__main__":
    result = run()
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")

