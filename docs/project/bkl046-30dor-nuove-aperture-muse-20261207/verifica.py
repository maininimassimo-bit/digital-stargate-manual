"""Compare signed MUSE H-alpha with the two frozen new 30 Dor apertures."""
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
    "protocol": "fe231b43d138f34fd5754b389915c5fbb7496f02e6fdcc6d8a5d2535805723d6",
    "geometryProgram": "38d7c751d45f55da46a124718fd491b5478863936be53165d62e57ea280ca1b5",
    "geometryReport": "2ae2c8e61d138fe6cb31f5f9c5a9548cf5842bd1f4622d2ee173484e40d5c71d",
    "centers": "a7e6a4e3f35bfe8caf20e24a3b512e8798484a202551790875e00f65a7bf543d",
    "museManifest": "a0ab1c2474105059e1b89c01e6c5ab68365bfa0c2ebcf71a52494a280cc958ec",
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
hook = '    grids[tuple(patch["musePixel"])] = (xx,yy)\n'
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
muse = json.loads(pinned(archive/"BKL046-30Dor-MUSE-cubo-ESO-20261203/riscontro.json","centers"))
centers = {tuple(p["musePixel"]):p for p in muse["rows"]}
data_bank = archive/"BKL046-30Dor-MUSE-PSF-continuo-appaiata-20261204/campo-esteso"
files = {item["label"]:item for item in json.loads(pinned(data_bank/"acquisizione.json","museManifest"))}
if set(files)!={"A818","A785","C003","C037"}:
    raise ValueError("Unexpected MUSE short exposure roster")


def line_map(item,sky,shape):
    path = data_bank/item["leaf"]
    if len(pinned(path,item["sha256"]))!=item["bytes"]:
        raise ValueError("MUSE cutout size differs")
    with fits.open(path,memmap=True) as images:
        pixels,variance = images["DATA"],images["STAT"]
        h = pixels.header
        if images[0].header["INSTRUME"]!="MUSE" or images[0].header["SPECSYS"]!="BARYCENT" or (
                h["CTYPE3"]!="AWAV" or h["CUNIT3"].casefold() not in ("angstrom","ang") or
                pixels.shape!=variance.shape):
            raise ValueError("Unexpected spectral coordinates")
        step = h.get("CD3_3",h.get("CDELT3"))
        wave = h["CRVAL3"]+(np.arange(pixels.shape[0])+1-h["CRPIX3"])*step
        blue,red,line = ((wave>=lo)&(wave<=hi) for lo,hi in ((6554,6560),(6575,6581),(6563,6574)))
        if min(blue.sum(),red.sum(),line.sum())<2 or step<=0:
            raise ValueError("Spectral window truncated")
        xx,yy = WCS(h).celestial.world_to_pixel(sky)
        finite = np.isfinite(xx)&np.isfinite(yy)
        ix = np.rint(np.where(finite,xx,-1)).astype(int)
        iy = np.rint(np.where(finite,yy,-1)).astype(int)
        inside = finite&(ix>=0)&(iy>=0)&(ix<pixels.shape[2])&(iy<pixels.shape[1])
        ids = np.flatnonzero(inside)
        used = blue|red|line
        index = (np.flatnonzero(used)[:,None],iy[ids][None,:],ix[ids][None,:])
        z,v = np.asarray(pixels.data[index],float),np.asarray(variance.data[index],float)
        valid = np.isfinite(z).all(axis=0)&np.isfinite(v).all(axis=0)&(v>0).all(axis=0)
        design = np.stack((np.ones(int(used.sum())),wave[used]-6568),axis=1)
        side = (blue|red)[used]
        coeff = np.linalg.lstsq(design[side],z[side][:,valid],rcond=None)[0]
        on = line[used]
        signal = (z[on][:,valid]-design[on]@coeff).sum(axis=0)*step
        full = np.full(ix.shape,np.nan)
        full[ids[valid]] = signal
        return full.reshape(shape), dict(stepAngstrom=float(step), blue=wave[blue].tolist(),
                                         red=wave[red].tolist(), line=wave[line].tolist())


measurements = {}
for (subset,radius), entry in scope["qualified"].items():
    if subset!="WFC3DeMCELS":
        raise ValueError("Unexpected selected scope")
    tag = entry["candidate"]
    seed, x, y, _, passed = geo["candidates"][tag]
    center = centers[tuple(seed)]
    xx,yy = grids[tuple(seed)]
    origin = SkyCoord(center["ra"],center["dec"],unit="deg")
    sky = SkyCoord(lon=xx.ravel()*u.arcsec,lat=yy.ravel()*u.arcsec,frame=origin.skyoffset_frame()).icrs
    rad = np.hypot(xx-x,yy-y)
    aperture,ring = rad<=radius,(rad>=6)&(rad<=8)
    maps, windows = {}, {}
    for key,item in files.items():
        maps[key],windows[key] = line_map(item,sky,xx.shape)
    groups = {name:[name] for name in maps}
    groups.update(A_pair=["A818","A785"],C_pair=["C003","C037"],all=["A818","A785","C003","C037"])
    rows = {}
    for scenario,(base_a,base_b) in entry["sample"].items():
        cases = {}
        for case, keys in groups.items():
            support = np.logical_and.reduce([np.isfinite(maps[name]) for name in keys])
            a,b = base_a&support,base_b&support
            coverage = [float(a.sum()/aperture.sum()),float(b.sum()/ring.sum())]
            allowed = min(coverage)>=.5
            result = dict(supportFractions=coverage,passes=allowed)
            if allowed:
                active = {**{k:maps[k] for k in keys},
                          **{k:entry["products"][scenario][k] for k in entry["names"]}}
                result["contrastMedianRing"]={k:float(v[a].mean()-np.median(v[b])) for k,v in active.items()}
                result["contrastMeanRing"]={k:float(v[a].mean()-v[b].mean()) for k,v in active.items()}
            cases[case] = result
        rows[scenario] = cases
    measurements[str(radius)] = dict(candidateIndex=tag, windows=windows, scenarios=rows)
if set(measurements)!={"3","5"}:
    raise ValueError("Frozen aperture set differs")
report = dict(schema="BKL046_30DOR_GEOMETRY_APERTURES_SHORT_MUSE_RESULT_V1",pins=pins, results=measurements,
              previousGeometryReplayedExactly=True, psfMatchingQualified=False, nativeExecutions=0,
              interFieldScaleFitted=False, scientificClosures=0)
with output.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")