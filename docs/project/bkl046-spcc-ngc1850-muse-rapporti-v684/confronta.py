"""Compare narrow-band colours of two stars independently of the missing third star."""

import hashlib
import io
import json
from pathlib import Path
import sys
import warnings
import zipfile

A = "4661271072268077952"
B = "4661271076597871488"
BANDS = ("F502N", "F656N", "F673N")
PINS = {
    A:"b51023d1fe350f85f386e9c2dc15cb1fd3fdb4cc8edcaaa4a7548519db9cb650",
    B:"f6253cefe4ffca53786282d6277fd5ddfdcccdc838d29fbfcf683849a8b5a3c5",
    "registration":"52e37ba605212d3549308bd983672ac17a23114b4c44f9f2cb50028705199bed",
    "xp":"e0ce03aa222658dcf28d9399737d2ea2f5194caec46ba8592cfe7c63ef67a468",
    "cte":"93b30620a739242ba12d30dfc5f598894cf5dc76412a96967e793fcb6ee7e3b1",
    "throughputs":"573fa11667da5501801d2d4cd92f3a7686e8069b4a37bd8c80acc759dc792e8e",
}


def pinned(path, key):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[key]:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def vacuum(air):
    a, b, c = 2.735182e-4, 131.4182, 2.76249e8
    return air*(1+a+b/air**2+c/air**4), 1+a-b/air**2-3*c/air**4


def integrate(nodes, values, mid):
    return np.diff(nodes)*(values[:-1] + 4*mid + values[1:])/6


def synthetic(air, flux_air, tw, throughput):
    wave, jac = vacuum(air)
    flux = flux_air / jac
    grid = np.union1d(tw, wave)
    mid = (grid[1:]+grid[:-1])/2
    weight = grid*np.interp(grid, tw, throughput, left=0, right=0)
    weight_mid = mid*np.interp(mid, tw, throughput, left=0, right=0)
    terms = integrate(grid, weight, weight_mid)
    sky = np.interp(grid, wave, flux, left=np.nan, right=np.nan)
    sky_mid = np.interp(mid, wave, flux, left=np.nan, right=np.nan)
    ok = np.isfinite(sky[1:]) & np.isfinite(sky[:-1]) & np.isfinite(sky_mid)
    coverage = float(terms[ok].sum() / terms.sum())
    counts = float(integrate(grid, weight*sky, weight_mid*sky_mid)[ok].sum())
    return counts, coverage


def extract(path, sid, center, bands):
    with fits.open(io.BytesIO(pinned(path,sid)),memmap=False) as hdus:
        data, var = hdus["DATA"].data, hdus["STAT"].data
        h = hdus["DATA"].header
        if data.shape != var.shape or h["CTYPE3"]!="AWAV" or h["CUNIT3"]!="angstrom":
            raise ValueError("Unexpected MUSE axes")
        air = h["CRVAL3"]+(np.arange(data.shape[0])+1-h["CRPIX3"])*h["CD3_3"]
        wcs = WCS(h,naxis=2)
        x, y = wcs.all_world2pix([center],0)[0]
        scale = 3600*np.sqrt(abs(np.linalg.det(wcs.pixel_scale_matrix)))
        j, i = np.mgrid[:data.shape[1],:data.shape[2]]
        rr = scale**2*((i-x)**2+(j-y)**2)
        good = np.isfinite(data) & np.isfinite(var) & (var>0)
        trials = {}
        for radius in (.4,.6,.8):
            core = rr<=radius**2
            for inner, outer in ((1.05,1.50),(1.15,1.65),(1.65,2.15)):
                ring = (rr>=inner**2)&(rr<=outer**2)
                n, m = int(core.sum()), int(ring.sum())
                if n<8 or m<25:
                    raise ValueError("Insufficient spaxels")
                valid = good[:,core].all(axis=1)&(good[:,ring].sum(axis=1)>=.8*m)
                off = np.where(good[valid][:,ring], data[valid][:,ring], np.nan)
                background = n*np.nanmedian(off,axis=1)
                flux = np.full(len(data),np.nan)
                flux[valid] = data[valid][:,core].sum(axis=1) - background
                values = {k:synthetic(air,flux,*band) for k,band in bands.items()}
                eligible = all(coverage >= .995 and counts > 0 for counts, coverage in values.values())
                ratios = None
                if eligible:
                    ratios = {k:values[k][0]/values["F656N"][0] for k in ("F502N","F673N")}
                trials[f"{radius}/{inner}-{outer}"] = dict(
                    corePixels=n, ringPixels=m, eligible=eligible, colourRatios=ratios,
                    responseCoverage={k:v[1] for k,v in values.items()},
                )
    return trials


def scenarios(rows, band):
    relevant = [x for x in rows if x["numerator"]==band and x["radiusPixels"]==3]
    indexed = {(x["padding"],x["noise"]):1+x["residualAfter"] for x in relevant}
    if not indexed or len(relevant)!=len(indexed):
        raise ValueError("Missing or repeated HST correction scenarios")
    return indexed


def main(root):
    storage = root/"BKL046-SPCC-NGC1850-MUSE-registrazione-v683"
    reg = json.loads(pinned(storage/"riscontro.json","registration"))
    xp = json.loads(pinned(root/"BKL046-SPCC-NGC1850-XP-v668/riscontro.json","xp"))
    cte = json.loads(pinned(root/"BKL046-SPCC-NGC1850-cte-pixel-v681/riscontro.json","cte"))
    gaia = {x["sourceId"]:x["ratios"] for x in xp["sources"]}
    bands = {}
    with zipfile.ZipFile(io.BytesIO(pinned(root/"BKL046-SPCC-WFC3-narrowband-v663/UVIS-stsci.zip","throughputs"))) as archive:
        for name in BANDS:
            raw = archive.read(f"wfc3_uvis2_{name.lower()}.txt")
            if hashlib.sha256(raw).hexdigest()!=xp["filterSha256"][name]:
                raise ValueError(f"Throughput hash mismatch: {name}")
            tw, tr = np.loadtxt(io.BytesIO(raw)).T
            if (np.diff(tw)<=0).any() or (tr<0).any():
                raise ValueError(f"Invalid sampled throughput: {name}")
            bands[name] = (tw,tr)
    stars = {}
    for d in reg["targetDiagnostic"]:
        sid = d["sourceId"]
        if sid in (A,B):
            if d["finitePixelsInCentralFiveByFive"]!=25 or d["peakDistancesAfterArcsec"][0]>.1:
                raise ValueError("Unverified geometry")
            stars[sid] = extract(storage/f"ricentrato-{sid}.fits",sid,d["cutoutCenterWorld"],bands)
    comparisons = {}
    for band in ("F502N","F673N"):
        ea, eb = (scenarios(cte["ratioScenarios"][sid],band) for sid in (A,B))
        if ea.keys()!=eb.keys():
            raise ValueError("HST scenarios differ between sources")
        g = gaia[B][band]["predictedGaiaRatio"]/gaia[A][band]["predictedGaiaRatio"]
        hst = {f"{p}/{n}":g*eb[p,n]/ea[p,n] for p,n in ea}
        muse = {scenario:stars[B][scenario]["colourRatios"][band]/a["colourRatios"][band]
                for scenario,a in stars[A].items() if a["eligible"] and stars[B][scenario]["eligible"]}
        residual = [h/m-1 for h in hst.values() for m in muse.values()]
        comparisons[band] = dict(gaia=g,hst=hst,muse=muse,
                                 hstOverMuseMinusOne=[min(residual),max(residual)])
    print(json.dumps(dict(schema="BKL046-MUSE-HST-pair-v684",denominator=A,numerator=B,
                          pins=PINS,stars=stars,comparisons=comparisons,
                          scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[2])
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning,WCS
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]))
