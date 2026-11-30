from collections import Counter
from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
from pathlib import Path
import runpy
import sys

root = Path(__file__).resolve().parent
long = Path("O:/BKL046-NGC288-recupero-carica-v1")
short = Path("O:/BKL046-NGC288-FLT-fotometria-v1")
sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
import astropy
import numpy as np

def check(path, expected):
    with path.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == expected, path.name
    return path

def load(path, pin):
    return json.loads(check(path, pin).read_bytes())

def fit_short(shorts, measure, sky):
    return tuple(item["v"] - np.median(item["v"][sky]) for item in shorts)

def evaluate(s, dq, pam, prior, guides, cfg, opts, rr, xx, yy, component):
    cap = cfg["stampRadius"]
    cx,cy = prior["centerXY"]
    window = np.s_[cy-cap:cy+cap+1,cx-cap:cx+cap+1]
    data = s.section[window].astype(float) * pam[window] / 130
    flags = np.asarray(dq.section[window], dtype=np.uint16)
    clean = np.isin(flags, cfg["allowedDQ"]) & np.isfinite(data)
    saturated = (flags & cfg["fullWellBit"]) != 0
    seeds = [tuple(k) for k in np.argwhere(saturated & (rr<=cfg["coreRadius"]))]
    trail = component(saturated, seeds)
    assert len(trail) == prior["trailPixels"]
    iy,ix = np.array(sorted(trail)).T
    mask = np.zeros_like(clean)
    mask[iy,ix] = True
    distance = np.min(np.hypot(yy[...,None]-(iy-cap), xx[...,None]-(ix-cap)),axis=2)
    allowed_trail = mask & np.isin(flags,[256,320]) & np.isfinite(data)
    aperture = rr <= cfg["radius"]
    short_valid = guides[0]["valid"] & guides[1]["valid"]
    support = aperture & (clean | allowed_trail) & short_valid
    n = int(support.sum())
    if n / int(aperture.sum()) < cfg["minimumSupport"] or not support[mask].all() or not support[rr<=cfg["coreRadius"]].all():
        return dict(status="INSUFFICIENT_COMMON_SUPPORT", support=n)
    tests = []
    for a,b in cfg["skyAnnuli"]:
        sky = (rr>=a) & (rr<=b) & clean & short_valid
        if int(sky.sum()) < cfg["minimumSky"]:
            return dict(status="INSUFFICIENT_COMMON_SKY", support=n)
        original = data - np.median(data[sky])
        refs = fit_short(guides, support, sky)
        for index in (0,1):
            target = refs[1-index]
            guide = refs[index]
            truth, observed = (float(v[support].sum()) for v in (target,original))
            assert truth > 0
            for lo,hi in opts["wingAnnuli"]:
                wings = support & clean & (distance>=opts["wingGuard"]) & (rr>=lo) & (rr<=hi)
                pixels = int(wings.sum())
                long_sum, guide_sum = (float(v[wings].sum()) for v in (original,guide))
                eligible = pixels >= opts["wingMinimum"] and min(long_sum,guide_sum)>0
                estimate = long_sum / guide_sum * float(guide[support].sum()) if eligible else None
                tests.append(dict(sky=[a,b],annulus=[lo,hi],guideIndex=index,wingPixels=pixels,
                    recordedErrorPct=100*(observed/truth-1),
                    transferErrorPct=100*(estimate/truth-1) if eligible else None))
    return dict(status="MEASURED", support=n, tests=tests)

def main():
    raw = (root/"protocollo.json").read_bytes()
    opts = json.loads(raw)
    assert (astropy.__version__,np.__version__) == ("7.2.0","2.3.5")
    prior = load(long/"riscontro.json",opts["longReportSha256"])
    cfg = load(long/"protocollo.json",opts["longProtocolSha256"])
    manifest = load(long/"manifest.json",opts["longManifestSha256"])
    scfg = load(short/"protocollo.json",opts["shortProtocolSha256"])
    se = runpy.run_path(str(check(short/"verifica.py",opts["shortEngineSha256"])))
    component = runpy.run_path(str(check(long/"verifica.py",opts["longEngineSha256"])))["component"]
    positions = load(short/"posizioni.json",scfg["files"]["posizioni.json"])["samples"]
    roots = se["roots"]
    cap = cfg["stampRadius"]
    yy,xx = np.mgrid[-cap:cap+1,-cap:cap+1]
    rr = np.hypot(xx,yy)
    pam = {c:fits.getdata(check(long/f"wfc{c}_newpam.fits", cfg["pins"][f"wfc{c}_newpam.fits"])) for c in (1,2)}
    with ExitStack() as stack:
        by_root = {}
        for rid in roots:
            name = f"inputs/{rid}.fits"
            by_root[rid] = se["detectors"](stack.enter_context(fits.open(check(short/name,scfg["files"][name]),memmap=False)),rid,"OMIT")
        short_stamps = {}
        for pos in positions:
            chip = pos["chip"]
            short_stamps[pos["gaiaDR3"],pos["root"]] = se["read_stamp"](
                by_root[pos["root"]][chip],pam[chip],pos["flcXY"],cap,scfg)
        cases = []
        for meta, entry in zip(manifest,prior["exposures"],strict=True):
            assert meta["root"] == entry["root"]
            path = check(long/meta["name"],meta["sha256"])
            with fits.open(path,memmap=False) as h:
                channels = {s.header["CCDCHIP"]:(s,h["DQ",s.ver]) for s in h if s.name=="SCI"}
                for key,row in sorted(entry["results"].items()):
                    nd = dict(exposure=meta["root"],source=key,priorStatus=row["status"])
                    if row["status"] != "MEASURED":
                        cases.append(dict(nd,status="PRIOR_EXCLUDED"))
                        continue
                    chip = row["chip"]
                    guides = [short_stamps[key,rid] for rid in roots]
                    assert all(g is not None for g in guides)
                    cases.append(dict(nd,**evaluate(*channels[chip],pam[chip],row,guides,cfg,opts,rr,xx,yy,component)))
    assert len(cases)==64 and sum(x["priorStatus"]=="MEASURED" for x in cases)==41
    qualified=[row for row in cases if row["status"]=="MEASURED"]
    summary=[]
    for annulus in opts["wingAnnuli"]:
        chosen=[[t for t in row["tests"] if t["annulus"]==annulus] for row in qualified]
        valid=[ts for ts in chosen if all(t["transferErrorPct"] is not None for t in ts)]
        assert all(len(ts)==4 for ts in chosen)
        good=sum(all(abs(t["transferErrorPct"])<=cfg["maxDifferencePct"] for t in ts) for ts in valid)
        summary.append(dict(annulus=annulus,measuredCases=len(valid),withinFiveInBothGuidesAndBackgrounds=good,
            recordedWithinFive=sum(all(abs(t["recordedErrorPct"])<=cfg["maxDifferencePct"] for t in ts) for ts in valid),
            medianAbsoluteTransferErrorPct=float(np.median([abs(t["transferErrorPct"]) for ts in valid for t in ts])) if valid else None))
    print(json.dumps(dict(protocolSha256=sha256(raw).hexdigest(),summary=summary,
        statusCounts=Counter(x["status"] for x in cases),distinctQualifiedSources=len({x["source"] for x in qualified}),
        scientificClosures=0,nativeRuns=0,cases=cases),sort_keys=True,indent=2,allow_nan=False))

if __name__ == "__main__":
    main()
