"""Replay the geometry selection and diagnose continuum terms on the same apertures."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

runtime, scipy, archive, output = map(Path, sys.argv[1:])
root = Path(__file__).parent
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from astropy import units as u

pins = {
    "protocol": "b522bfb492fead511f23bce14aea945770ed3db9993fc9998bc8831b508d44fc",
    "geometryProgram": "38d7c751d45f55da46a124718fd491b5478863936be53165d62e57ea280ca1b5",
    "geometryReport": "2ae2c8e61d138fe6cb31f5f9c5a9548cf5842bd1f4622d2ee173484e40d5c71d",
    "muse": "a7e6a4e3f35bfe8caf20e24a3b512e8798484a202551790875e00f65a7bf543d",
    "rawManifest": "12c3dc64597fdc6fde23bea332d0d42268f0b60b2e8324bb3598587024c05ef4",
    "sulfurManifest": "64a850d09288c59f6b28e49d694583b07ac53866df92a784692fd065720098a5",
}


def pinned(path,key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=pins.get(key,key):
        raise ValueError(f"{path.name} digest differs")
    return raw


protocol = json.loads(pinned(root/"protocollo.json","protocol"))
bank = root.parent/"BKL046-30Dor-Nuove-Aperture-Copertura-20261207"
driver = bank/"verifica.py"
previous = pinned(bank/"riscontro.json","geometryReport")
geometry_source = pinned(driver,"geometryProgram").decode("utf-8-sig")
needle = '    centers = SkyCoord(patch["ra"],patch["dec"],unit="deg")'
if geometry_source.count(needle)!=1:
    raise ValueError("Geometry hook boundary differs")
hook = '    grids[tuple(patch["musePixel"])] = (clear,smooth,xx,yy)\n'
grids = {}
scope = {"__file__":str(driver),"grids":grids}
args = sys.argv
with TemporaryDirectory(dir=root,prefix="geometry-replay-") as work:
    temporary = Path(work)/"sample.json"
    try:
        sys.argv = [str(driver),str(runtime),str(scipy),str(archive),str(temporary)]
        exec(compile(geometry_source.replace(needle,hook+needle),str(driver),"exec"),scope)
    finally:
        sys.argv = args
    if temporary.read_bytes()!=previous:
        raise ValueError("Previous geometry output differs")
geo = json.loads(previous)
muse = json.loads(pinned(archive/"BKL046-30Dor-MUSE-cubo-ESO-20261203/riscontro.json","muse"))
centers = {tuple(p["musePixel"]):p for p in muse["rows"]}
raw_bank = archive/"BKL046-30Dor-DeMCELS-continuuum-20261203"
sulfur_bank = archive/"BKL046-30Dor-DeMCELS-formula-continuo-20261203"
raw_images = json.loads(pinned(raw_bank/"ingressi.json","rawManifest"))["assets"]
sulfur = json.loads(pinned(sulfur_bank/"sii-acquisizione.json","sulfurManifest"))
assets = {tile:{} for tile in ("LMC_c45_T09","LMC_c47_T08")}
for item in raw_images:
    assets[item["tile"]][item["product"]] = (raw_bank/item["name"],item["sha256"])
for item in sulfur:
    assets[item["tile"]][item["mode"]] = (sulfur_bank/item["file"],item["sha256"])
if any(set(tile)!={"N662","r","N673.t060","N673.t400"} for tile in assets.values()):
    raise ValueError("Product roster differs")


def sample(path,digest,sky,shape):
    pinned(path,digest)
    with fits.open(path,memmap=True) as hdus:
        x,y = WCS(hdus[0].header).celestial.world_to_pixel(sky)
        im = hdus[0].data
        finite = np.isfinite(x)&np.isfinite(y)
        ix = np.rint(np.where(finite,x,-1)).astype(int)
        iy = np.rint(np.where(finite,y,-1)).astype(int)
        mask = finite&(ix>=0)&(iy>=0)&(ix<im.shape[1])&(iy<im.shape[0])
        pixels = np.full(ix.shape,np.nan)
        pixels[mask] = im[iy[mask],ix[mask]]
        return pixels.reshape(shape)


results = {}
for (subset,radius), entry in scope["qualified"].items():
    if subset!="WFC3DeMCELS":
        raise ValueError("Unexpected selected scope")
    tag = entry["candidate"]
    seed, x, y, _, passed = geo["candidates"][tag]
    center = centers[tuple(seed)]
    clear, smooth, xx, yy = grids[tuple(seed)]
    origin = SkyCoord(center["ra"],center["dec"],unit="deg")
    sky = SkyCoord(lon=xx.ravel()*u.arcsec,lat=yy.ravel()*u.arcsec,frame=origin.skyoffset_frame()).icrs
    aperture, ring = np.hypot(xx-x,yy-y)<=radius,(np.hypot(xx-x,yy-y)>=6)&(np.hypot(xx-x,yy-y)<=8)
    tiles = {tile:{key:sample(*params,sky,xx.shape) for key,params in images.items()}
             for tile,images in assets.items()}
    row = {}
    for label, (original_a,original_b) in entry["sample"].items():
        candidates = {}
        for tile, inputs in tiles.items():
            published = entry["maps"][tile]
            mask = clear & np.isfinite(published)
            for image in inputs.values():
                mask &= np.isfinite(image)
            width = scope["widths"]["kernelScenarios"][label]["differentialKernelFwhmArcsec"][tile]
            images = {key:smooth(data,mask,width) for key,data in {"published":published,**inputs}.items()}
            candidates[tile] = images
        common = np.logical_and.reduce([np.isfinite(values["published"]) for values in candidates.values()])
        a,b = original_a&common,original_b&common
        support = [float(a.sum()/aperture.sum()),float(b.sum()/ring.sum())]
        allowed = min(support)>=.5
        row[label] = dict(supportFractions=support, sameSupport=bool(np.array_equal(a,original_a)
                          and np.array_equal(b,original_b)),passes=allowed,tiles={})
        if not allowed:
            continue
        for tile, items in candidates.items():
            ha,r = items["N662"],items["r"]
            maps = dict(rawN662=ha, rawR=r, rawN673Short=items["N673.t060"], rawN673Long=items["N673.t400"],
                        rUnit=ha-r, published=items["published"])
            for mode in ("N673.t060","N673.t400"):
                maps[mode] = ha-(1480*r-160*ha-100*items[mode])/(1480-160-100)
            med = {key:float(v[a].mean()-np.median(v[b])) for key,v in maps.items()}
            avg = {key:float(v[a].mean()-v[b].mean()) for key,v in maps.items()}
            if row[label]["sameSupport"]:
                old = geo["selected"][f"{subset}/{radius}"]["contrasts"][label]["filtered"][tile]
                np.testing.assert_array_equal(med["published"],old)
            parts = {}
            for mode,sulfur_key in (("N673.t060","rawN673Short"),("N673.t400","rawN673Long")):
                terms = [1380/1220*avg["rawN662"],-1480/1220*avg["rawR"],100/1220*avg[sulfur_key]]
                np.testing.assert_allclose(sum(terms),avg[mode],atol=2e-10,rtol=0.)
                parts[mode] = terms
            row[label]["tiles"][tile] = dict(medianRingContrast=med,meanRingContrast=avg,linearTerms=parts)
    results[str(radius)] = dict(candidateIndex=tag,scenarios=row)
if set(results)!={"3","5"}:
    raise ValueError("Frozen aperture set differs")
report = dict(schema="BKL046_30DOR_GEOMETRY_APERTURES_EQ6_RESULT_V1",pins=pins, results=results,
              previousGeometryReplayedExactly=True, linearChecksVerified=True, psfMatchingQualified=False,
              nativeExecutions=0, scientificClosures=0)
with output.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")