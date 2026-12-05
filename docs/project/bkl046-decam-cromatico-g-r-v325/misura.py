"""Paired DECam instrumental growth and color on the frozen Gaia sample."""
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT.parent / "BKL046-ACS-WFC-runtime-7.2.0"))
import numpy as np
from astropy.io import fits

G = ROOT.parent / "BKL046-DECam-coppie-g-r-FITS-v324"
R = Path("U:/coordinatore-r4-bkl046/BKL046-DECam-90s-FITS-v1")
GAIA = ROOT.parent / "BKL046-DECam-Gaia-astrometria-v1"
PIN = "7a84f28504dfece7e64fcbc84c6aab64904a64d7b62342b10f68241f298b560b"
YY, XX = np.mgrid[-13:14, -13:14]


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw


def image(stack, folder, tickets, ccd):
    hdus = {}
    for kind in ("sci", "dq"):
        record = tickets[kind]
        raw = checked(folder / record["file"], record["sha256"])
        hdus[kind] = stack.enter_context(fits.HDUList.fromstring(raw))
    source = hdus["sci"][ccd]
    quality = hdus["dq"][ccd].data
    saturation = min(source.header[key] for key in ("SATURATA", "SATURATB"))
    array = source.data
    header = hdus["sci"][0].header
    context = {key: header.get(key, source.header.get(key)) for key in
               ("DATE-OBS", "EXPTIME", "FILTER", "AIRMASS", "AIRMASS1", "AIRMASS2",
                "FWHM", "SEEING", "DIMMSEE", "MAGZERO", "PLVER")}
    return array, quality, saturation, context


def background(distance2, values, good, radii):
    lo, hi = radii
    annulus = (distance2 >= lo**2) & (distance2 < hi**2)
    if annulus.sum() < 40 or not good[annulus].all():
        return None
    return float(np.median(values[annulus]))


def evaluate(frame, xy, plan):
    sci, dq, saturation, _ = frame
    x, y = xy
    ix, iy = np.rint(xy).astype(int)
    values = sci[iy-13:iy+14, ix-13:ix+14].astype(float)
    qual = dq[iy-13:iy+14, ix-13:ix+14]
    if values.shape != XX.shape:
        return {}, "edge"
    xx, yy = XX + ix, YY + iy
    good = np.isfinite(values) & (qual == 0) & (values < saturation)
    fixed_distance2 = (xx-x)**2 + (yy-y)**2
    seed = background(fixed_distance2, values, good, plan["backgrounds"][0])
    centers = {"fixed": (x, y)}
    centroid = "invalid"
    core = fixed_distance2 < 9
    if seed is not None and good[core].all():
        weights = np.maximum(0, values[core] - seed)
        if weights.sum() > 0:
            xc = float(np.average(xx[core], weights=weights))
            yc = float(np.average(yy[core], weights=weights))
            shift = float(np.hypot(xc-x, yc-y))
            if shift <= 1.5:
                centers["centroid"] = (xc, yc)
                centroid = shift
    variants = {}
    count = plan["subpixelsPerAxis"]
    sub = (np.arange(count) + .5) / count - .5
    for name, (xc, yc) in centers.items():
        dx, dy = xx-xc, yy-yc
        small = (dx[:, :, None, None] + sub[None, None, :, None])**2
        small = small + (dy[:, :, None, None] + sub[None, None, None, :])**2
        apertures = [np.mean(small < radius**2, axis=(2, 3))
                     for radius in plan["aperturesPixels"]]
        support = apertures[-1] > 0
        for index, radii in enumerate(plan["backgrounds"]):
            key = f"{name}-{index}"
            level = background(dx**2 + dy**2, values, good, radii)
            if level is None or not good[support].all():
                variants[key] = {"abstained": "background_or_aperture_quality"}
                continue
            flux = [float(np.sum(w[support]*(values[support]-level))) for w in apertures]
            if not 0 < flux[0] < flux[1] < flux[2]:
                variants[key] = {"abstained": "nonpositive_or_nonmonotonic_flux"}
                continue
            variants[key] = dict(growth2=flux[0]/flux[2], growth3=flux[1]/flux[2],
                                 instrumentalMag5=-2.5*np.log10(flux[2]))
    return variants, centroid


def stats(stars, metric):
    primary = [s["delta"]["fixed-0"][metric] for s in stars if "fixed-0" in s["delta"]]
    all_six = [s for s in stars if len(s["delta"]) == 6]
    intervals = [(min(v[metric] for v in s["delta"].values()),
                  max(v[metric] for v in s["delta"].values())) for s in all_six]
    medians = {}
    for variant in sorted({k for s in stars for k in s["delta"]}):
        matched = [s["delta"][variant][metric] for s in all_six]
        if matched:
            medians[variant] = float(np.median(matched))
    return dict(primaryN=len(primary), primaryMedian=float(np.median(primary)) if primary else None,
                completeSensitivityN=len(all_six), stablePositive=sum(lo > 0 for lo, hi in intervals),
                stableNegative=sum(hi < 0 for lo, hi in intervals), allSixMedians=medians)


def color_relation(stars):
    paired = [s for s in stars if s["gaiaBpRp"] is not None and "fixed-0" in s["delta"]]
    x = np.asarray([s["gaiaBpRp"] for s in paired])
    y = np.asarray([s["delta"]["fixed-0"]["instrumentalMag5"] for s in paired])
    if len(x) < 3 or np.ptp(x) == 0 or np.ptp(y) == 0:
        return dict(n=len(x), status="insufficient")
    x0, y0 = x-x.mean(), y-y.mean()
    slope = float(x0 @ y0 / (x0 @ x0))
    return dict(n=len(x), pearson=float(np.corrcoef(x, y)[0, 1]), slope=slope,
                colorSpan=float(np.ptp(x)), residualRms=float(np.sqrt(np.mean((y0-slope*x0)**2))))


def main():
    plan = json.loads(checked(ROOT / "protocollo.json", PIN))
    qualified = json.loads(checked(G / "riscontro.json", plan["qualificationSha256"]))
    g = json.loads(checked(G / "acquisizione.json", plan["gInputsSha256"]))
    r = json.loads(checked(R / "acquisizione-parziale.json", plan["rInputsSha256"]))["visits"]
    gaia = json.loads(checked(GAIA / "riscontro.json", plan["gaiaSha256"]))
    colors = {m["sourceId"]: m["photometry"] for f in gaia["fields"] for m in f["matches"]
              if m.get("strictSubset")}
    results = []
    for pair in qualified["pairs"]:
        with ExitStack() as stack:
            gf = image(stack, G, g[pair["g"]], pair["ccd"])
            rf = image(stack, R, r[pair["r"]], pair["ccd"])
            stars = []
            for item in pair["stars"]:
                if not item["bothValid"]:
                    continue
                sid = item["sourceId"]
                gp, gs = evaluate(gf, item["g"]["xy"], plan)
                rp, rs = evaluate(rf, item["r"]["xy"], plan)
                paired = {}
                for key in sorted(gp.keys() & rp.keys()):
                    if "abstained" not in gp[key] and "abstained" not in rp[key]:
                        paired[key] = {m: gp[key][m]-rp[key][m] for m in gp[key]}
                bp, red = (colors[sid].get(key) for key in ("phot_bp_mean_mag", "phot_rp_mean_mag"))
                color = bp-red if bp is not None and red is not None else None
                stars.append(dict(sourceId=sid, gaiaBpRp=color, centroidShift=dict(g=gs, r=rs),
                                  delta=paired, estimators=dict(g=gp, r=rp)))
            result = {key: pair[key] for key in ("field", "ccd", "r", "g", "secondsFromRMidpoint")}
            result.update(stars=stars, header=dict(g=gf[3], r=rf[3]),
                          growth2=stats(stars, "growth2"), growth3=stats(stars, "growth3"),
                          colorRelation=color_relation(stars))
            results.append(result)
    if sum(len(p["stars"]) for p in results) != 66:
        raise ValueError("Frozen cohort count mismatch")
    receipt = dict(schema="BKL046_DECAM_GR_APERTURE_CONTROLS_RESULT_V1", planSha256=PIN, pairs=results,
                   scientificClosures=0, causalFilterEffectEstablished=False, pixInsightStarted=False)
    output = Path(sys.argv[1])
    raw = (json.dumps(receipt, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    with output.open("xb") as stream:
        stream.write(raw)
    print(sha256(raw).hexdigest())


if __name__ == "__main__":
    main()

