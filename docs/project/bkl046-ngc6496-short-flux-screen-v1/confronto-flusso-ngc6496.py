"""Compare NGC6496 fluxes on archived, astrometric-holdout ACS short exposures."""
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

base = Path(__file__).resolve().parent
astro = runpy.run_path(str(base / "concordanza-gaia.py"))
np, fits, WCS = (astro[k] for k in ("np", "fits", "WCS"))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def roster(hdus, alignment, catalogue, cfg):
    results = {}
    for version, quality in alignment["chips"].items():
        ext = int(version)
        require(quality["status"] == "PASS" and quality["holdoutP90Px"] <= .75, version)
        ra, dec, ids, g, ruwe = astro["gaia_sky"](catalogue, quality["epochTcbJulianYear"], cfg)
        sci, err, dq = (hdus[k, ext] for k in ("SCI", "ERR", "DQ"))
        require(sci.header["BUNIT"].strip().upper() == "ELECTRONS" and
                sci.header["CCDCHIP"] == quality["chip"], version)
        w = WCS(sci.header, fobj=hdus)
        predicted = np.array(w.all_world2pix(ra, dec, 0, quiet=True)).T
        valid = np.isfinite(predicted).all(axis=1)
        corrected = predicted.copy()
        corrected[valid] += astro["design"](predicted[valid]) @ np.asarray(quality["affineDeltaCoefficients"])
        inside = valid & (corrected[:,0] >= 0) & (corrected[:,0] < sci.shape[1])
        inside &= (corrected[:,1] >= 0) & (corrected[:,1] < sci.shape[0])
        nearby = corrected[inside]
        for i in np.flatnonzero(inside & (g >= cfg["anchorGmag"][0]) &
                               (g <= cfg["anchorGmag"][1]) & (ruwe <= cfg["maximumRuWe"])):
            sid = str(ids[i])
            require(sid not in results, f"Duplicate prediction for {sid}")
            if int(np.floor(predicted[i]/cfg["tilePx"]).sum()) % 2 != 1:
                continue
            pos = corrected[i]
            distances = np.sum((nearby-pos)**2, axis=1)
            if np.count_nonzero(distances < cfg["minimumNeighbourPx"]**2) != 1:
                continue
            results[sid] = (sci, err, dq, pos, float(g[i]), quality["chip"])
    return results


def stamp(row, areas, radius, cfg, exptime):
    sci, err, dq, guess, _, chip = row
    measured = astro["centroid"](sci, err, dq, guess, cfg)
    if measured is None or np.linalg.norm(measured-guess) > cfg["centroidResidualMaxPx"]:
        return None
    x,y = np.rint(measured).astype(int)
    if not (radius <= x < sci.shape[1]-radius and radius <= y < sci.shape[0]-radius):
        return None
    region = np.s_[y-radius:y+radius+1, x-radius:x+radius+1]
    z, e, q = (np.asarray(plane.section[region]) for plane in (sci, err, dq))
    pam = areas[chip][region]
    require(pam.shape == z.shape and np.isfinite(pam).all() and (pam > 0).all(), chip)
    valid = np.isin(q,cfg["allowedDQ"]) & np.isfinite(z) & np.isfinite(e) & (e>0)
    return dict(v=z.astype(float)*pam/exptime, valid=valid, xy=[int(x),int(y)],
                centresPx=measured.tolist(), predictedPx=guess.tolist(), chip=chip)


def measures(stamps, distance, cfg):
    good = stamps[0]["valid"] & stamps[1]["valid"]
    core = distance <= cfg["coreRadius"]
    output = []
    for lower, upper in cfg["skyAnnuli"]:
        sky = good & (distance >= lower) & (distance <= upper)
        for r in cfg["apertures"]:
            nominal = distance <= r
            used = good & nominal
            coverage = float(used.sum()/nominal.sum())
            row = dict(radius=r, sky=[lower,upper], support=coverage, skyPixels=int(sky.sum()))
            if not good[core].all() or coverage < cfg["minimumSupport"] or sky.sum() < cfg["minimumSky"]:
                output.append(dict(row, status="INSUFFICIENT_SUPPORT"))
                continue
            flux = [float((s["v"][used]-np.median(s["v"][sky])).sum()) for s in stamps]
            if min(flux) <= 0:
                output.append(dict(row, status="NONPOSITIVE_SIGNAL"))
                continue
            delta = 200*(flux[1]-flux[0])/sum(flux)
            output.append(dict(row, status="MEASURED", rates=flux, symmetricDifferencePct=delta,
                               withinFivePct=abs(delta)<=cfg["maxDifferencePct"]))
    return output


def main():
    cfg_bytes = (base / "protocollo-flusso-ngc6496.json").read_bytes()
    cfg = json.loads(cfg_bytes)
    for name, wanted in cfg["pins"].items():
        astro["pinned"](base/name, wanted, raw=False)
    catalogue = (base / "gaia/NGC6496.xml").read_bytes()
    alignment = json.loads((base / "riscontro-astrometria.json").read_bytes())["exposures"]
    areas = {chip: fits.getdata(base / f"wfc{chip}_newpam.fits") for chip in (1,2)}
    cap = max(hi for _,hi in cfg["skyAnnuli"])
    distance = np.hypot(*np.mgrid[-cap:cap+1,-cap:cap+1])
    with ExitStack() as stack:
        pairs = []
        for root in cfg["roots"]:
            path = base / "flt" / f"{root}_flt.fits"
            hdus = stack.enter_context(fits.open(path,memmap=False))
            t = hdus[0].header["EXPTIME"]
            require(t == 30 and hdus[0].header["ROOTNAME"].lower()==root, root)
            pairs.append(roster(hdus, alignment[root], catalogue, cfg))
        rows = []
        for sid in sorted(pairs[0].keys() & pairs[1].keys(), key=int):
            record = [p[sid] for p in pairs]
            stamps = [stamp(x,areas,cap,cfg,30) for x in record]
            if any(x is None for x in stamps):
                rows.append(dict(gaiaDR3=sid,magG=record[0][4],status="CENTRE_OR_EDGE_REJECTED"))
                continue
            points = [{k:v for k,v in x.items() if k not in ("v","valid")} for x in stamps]
            rows.append(dict(gaiaDR3=sid,magG=record[0][4],status="COMPARED",points=points,
                             measures=measures(stamps,distance,cfg)))
    summary = []
    for r in cfg["apertures"]:
        pairs = [[m for m in row.get("measures",[]) if m["radius"]==r] for row in rows]
        both = [x for x in pairs if len(x)==2 and all(y["status"]=="MEASURED" for y in x)]
        summary.append(dict(radius=r,measuredBothBackgrounds=len(both),
                            withinFivePctBoth=sum(all(y["withinFivePct"] for y in x) for x in both),
                            maxAbsoluteDifferencePct=max((abs(y["symmetricDifferencePct"])
                                                          for x in both for y in x),default=None)))
    report = dict(protocolSha256=sha256(cfg_bytes).hexdigest(), field="NGC6496", roots=cfg["roots"],
                  sampleStatuses=Counter(x["status"] for x in rows), summary=summary,
                  results=rows, absoluteFluxQualified=False, saturationRecoveryQualified=False,
                  scientificClosures=0)
    record = (json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    path = base / "riscontro-flusso-ngc6496.json"
    if sys.argv[1:] == ["--verify"]:
        require(path.read_bytes()==record,"Photometry replay differs")
    else:
        require(not sys.argv[1:],"Unknown arguments")
        with path.open("xb") as stream:
            stream.write(record)
    print(json.dumps({key:report[key] for key in ("sampleStatuses","summary")}))


if __name__ == "__main__":
    main()
