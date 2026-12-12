"""Check M42 CR2 geometry against Gaia DR3, using the author FITS only as a seed."""
from hashlib import sha256
from pathlib import Path
import csv
import json
import os
import sys
from zipfile import ZipFile

root, decoder, dependencies, scipy_path, vc = map(Path, sys.argv[1:])
manifest_pin = "64a6940383b2b337ac5f21b5c67cce9f67211304f1850f4e334cd8b8a7363568"
gaia_pin = "6768a871e92c1a74e1517e90ca42f0f445bf1e8f9f7e3d19f335357c9e62b46f"
decoder_pin = "fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562"


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return data


captures = json.loads(pinned(root / "acquisizione.json", manifest_pin))["originals"]
rows = sorted((x for x in captures if x["member"].split("/")[-2] == "lights"),
              key=lambda x: (x["originalLocalTime"], x["name"]))
gaia = list(csv.DictReader(pinned(root / "gaia-dr3-orion-cone.csv", gaia_pin).decode().splitlines()))
if len(rows) != 16 or len(gaia) != 3205 or len({x["source_id"] for x in gaia}) != len(gaia):
    raise ValueError("Unexpected input census")
wcs_header = root / "riscontro-header-fits.json"
wcs_bytes = pinned(wcs_header, "32d86c45f5db06ede000ceabf06c2fa362edab9248d7a25647c9f86010b475d5")
wcs_receipt = json.loads(wcs_bytes)["OrionNebula2.fit"]
if wcs_receipt["headerSha256"] != "d0b141ef65f5c8daf2c7cd4667ea40bd8684b48953581bad32e04fd5d4258b78":
    raise ValueError("Unexpected FITS header provenance")

packages = decoder / "rawpy-wheel"
wheel = decoder / "rawpy-0.25.1-cp312-cp312-win_amd64.whl"
pinned(wheel, decoder_pin)
with ZipFile(wheel) as archive:
    for name in archive.namelist():
        if name.startswith("rawpy/") and not name.endswith("/"):
            if archive.read(name) != (packages / name).read_bytes():
                raise ValueError(f"Unpinned decoder member: {name}")
handles = [os.add_dll_directory(str(d)) for d in (packages / "rawpy", vc)]
sys.path[:0] = [str(packages), str(dependencies), str(scipy_path)]
import numpy as np
import rawpy
from astropy.io.fits import Header
from astropy.wcs import WCS
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.spatial import cKDTree

keys = ("CTYPE", "CRVAL", "CRPIX", "CDELT", "PC")
cards = [x.ljust(80) for x in wcs_receipt["cards"] if x[:8].strip().startswith(keys)]
wcs = WCS(Header.fromstring("".join(cards)), naxis=2)
coords = np.array([(float(x["ra"]),float(x["dec"])) for x in gaia])
for i, star in enumerate(gaia):
    if star["pmra"] and star["pmdec"]:
        coords[i,0] += 6.17*float(star["pmra"]) / (3.6e6*np.cos(np.deg2rad(coords[i,1])))
        coords[i,1] += 6.17*float(star["pmdec"]) / 3.6e6
projected = (wcs.all_world2pix(coords,0)-0.5)*0.5
extent = np.array([1954,1301])
magnitudes = np.array([float(x["phot_g_mean_mag"]) for x in gaia])
source_ids = np.array([x["source_id"] for x in gaia])
center = extent / 2
holdout_grid = np.array([6,4])


def refine(left, mid, right):
    denom = left-2*mid+right
    out = np.zeros_like(denom)
    valid = denom < -1e-8
    out[valid] = np.clip(0.5*(left[valid]-right[valid])/denom[valid], -.5, .5)
    return out


def detect(row):
    path = root / row["name"]
    pinned(path,row["sha256"])
    with rawpy.imread(str(path)) as raw:
        visible = raw.raw_image_visible
        first,second = visible[0::2,1::2], visible[1::2,0::2]
        green = (first.astype(np.float32)+second)*.5
        saturated = (first >= raw.white_level-16) | (second >= raw.white_level-16)
    dog = gaussian_filter(green,.85)-gaussian_filter(green,3.2)
    peaks = (dog==maximum_filter(dog,9)) & ~maximum_filter(saturated,9)
    peaks[:8,:] = peaks[-8:,:] = peaks[:,:8] = peaks[:,-8:] = False
    y,x = np.where(peaks)
    order = np.argsort(dog[y,x],kind="stable")[-2000:][::-1]
    y,x = y[order],x[order]
    dy = refine(dog[y-1,x],dog[y,x],dog[y+1,x])
    dx = refine(dog[y,x-1],dog[y,x],dog[y,x+1])
    return np.column_stack((x+dx,y+dy))


def design(xy):
    return np.column_stack((np.ones(len(xy)),(xy-center)/center))


def unique_matches(origin, tree, radius, gap):
    dist, ix = tree.query(origin,k=2,distance_upper_bound=radius+gap+1)
    valid = (dist[:,0]<=radius) & (dist[:,1]-np.minimum(dist[:,0],radius)>=gap)
    chosen = np.flatnonzero(valid)
    best = {}
    for i in chosen:
        j = int(ix[i,0])
        if j not in best or dist[i,0] < dist[best[j],0]:
            best[j]=i
    return np.array(sorted(best.values()),dtype=int),ix[:,0],dist[:,0]


def solve_seed(xy, stars, tree):
    cloud = [stars[k]-p for p,indices in zip(xy,tree.query_ball_point(xy,105.))
             for k in indices]
    if not cloud:
        return None
    h,edges_x,edges_y = np.histogram2d(*np.array(cloud).T,bins=70,range=[[-105,105]]*2)
    h = gaussian_filter(h,.65)
    a = design(xy)
    best = None
    for flat in np.argsort(h.ravel())[-10:][::-1]:
        i,j = np.unravel_index(flat,h.shape)
        bias = np.array([(edges_x[i]+edges_x[i+1])/2,(edges_y[j]+edges_y[j+1])/2])
        coeff = np.vstack((bias,np.zeros((2,2))))
        for radius in (5.,3.5,2.4):
            keep,indices,_ = unique_matches(xy+a@coeff,tree,radius,.35)
            if len(keep)<20 or np.linalg.matrix_rank(a[keep])!=3:
                break
            coeff = np.linalg.lstsq(a[keep],stars[indices[keep]]-xy[keep],rcond=None)[0]
        keep,indices,dist=unique_matches(xy+a@coeff,tree,2.4,.35)
        score=(len(keep),-float(dist[keep].sum()))
        if best is None or score>best[0]:
            best=score,coeff
    return best


def masked_candidates(sign):
    xy = np.where(sign>0,projected,extent-1-projected)
    inside = ((xy>=85)&(xy<extent-85)).all(axis=1)
    xy, ids, mags = xy[inside],source_ids[inside],magnitudes[inside]
    cells=(xy/extent*holdout_grid).astype(int)
    training=cells.sum(axis=1)%2==0
    return xy,ids,mags,cells,training


def summarize(shift, tree, ids, cells, observed):
    nearest,ix,dist=unique_matches(shift,tree,2.4,.65)
    negative = []
    for dx,dy in ((17,23),(-23,17),(25,-19),(-19,-24)):
        selected,_,_=unique_matches(shift+[dx,dy],tree,2.4,.65)
        negative.append(len(selected))
    return dict(
        predicted=len(ids), uniqueNear=len(nearest),
        holdoutCells=len({tuple(pair) for pair in cells[nearest]}),
        residualP90SensorPx=float(np.percentile(dist[nearest]*2,90)) if len(nearest) else None,
        negativeShiftMatches=negative,
        matches=[dict(sourceId=str(ids[i]),detectorKey=int(ix[i]),residualSensorPx=float(dist[i]*2),
                      xyGreen=observed[ix[i]].tolist())
                 for i in nearest],
    )


flips = [np.array([x,y]) for x in (1,-1) for y in (1,-1)]
first = detect(rows[0])
first_tree = cKDTree(first)
trained = []
for sign in flips:
    xy,ids,mags,cells,training=masked_candidates(sign)
    subset=training & (mags<12.5)
    model=solve_seed(xy[subset],first,first_tree)
    trained.append((model[0][0] if model else 0,sign))
trained.sort(key=lambda t:t[0],reverse=True)
print("Training orientation controls:",[(n,sign.tolist()) for n,sign in trained],flush=True)
if trained[0][0]<35 or trained[0][0]-trained[1][0]<20:
    raise ValueError("No distinguishable orientation on training cells")
xy,ids,mags,cells,training=masked_candidates(trained[0][1])
subset=training & (mags<12.5)
holdout=~training & (mags<12.5)
results=[]
for i,row in enumerate(rows):
    observed=first if i==0 else detect(row)
    tree=first_tree if i==0 else cKDTree(observed)
    score,coeff=solve_seed(xy[subset],observed,tree)
    result=summarize(xy[holdout]+design(xy[holdout])@coeff,tree,ids[holdout],cells[holdout],observed)
    results.append(dict(name=row["name"],trainingAnchors=score[0],affineCorrection=coeff.tolist(),**result))
    print(row["name"],score[0],result["uniqueNear"],result["negativeShiftMatches"],
          result["residualP90SensorPx"],flush=True)

with (root/"riscontro-gaia-dr3-avanzato.json").open("x",encoding="utf-8",newline="\n") as out:
    print(json.dumps(dict(
        schema="BKL046_M42_GAIA_DR3_SPATIAL_HOLDOUT_V2",
        manifestSha256=manifest_pin,gaiaSha256=gaia_pin,
        fitsHeaderReceiptSha256=sha256(wcs_bytes).hexdigest(),
        catalogEpoch=2016.0, propagatedEpoch=2022.17,
        trainingOrientation=[[n,sign.tolist()] for n,sign in trained],
        trainingMagCut=12.5,holdoutMagCut=12.5,holdoutRadiusSensorPx=4.8,
        results=results
    ),indent=2,sort_keys=True),file=out)