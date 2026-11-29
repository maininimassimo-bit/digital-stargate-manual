import csv
from itertools import groupby
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

sys.path.insert(0, sys.argv.pop(1))

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord


def image_hdu(hdus):
    image, = (hdu for hdu in hdus if hdu.header.get("NAXIS") == 2 and hdu.is_image)
    return image


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def checked_json(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Input changed: {path}")
    return json.loads(raw)


def freeze(path, result):
    data = (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as stream:
            stream.write(data)


def main():
    base, original, independent, upstream, geometry_file, gaia_file, capture, catalog = map(Path, sys.argv[1:])
    geometry_hash = "c927342ac9b9a1755034adb45cd060a4345861bd3683ed6d1ab14f2fd9bfe61a"
    gaia_hash = "e205be51911ba9d4ea5a8132c0ec2dc2133f5049049e02da0f0531be75912071"
    geometry = checked_json(geometry_file, geometry_hash)
    gaia = checked_json(gaia_file, gaia_hash)
    if not gaia["associationPassed"] or digest(capture) != geometry["captureZip"]:
        raise ValueError("IC 1805 certificate or capture changed")
    with ZipFile(capture) as archive, archive.open(gaia["field"]["fitsMember"]) as stream:
        header = fits.Header.fromfile(stream)
    header_hash = sha256(header.tostring().encode("ascii")).hexdigest()
    if header_hash != gaia["inputs"]["header"]:
        raise ValueError("FITS astrometric header changed")

    grid = np.array([(x, y) for y in range(12) for x in range(16)])
    cell = geometry["cell"]
    if geometry["shape"] != [16 * cell, 12 * cell]:
        raise ValueError("Grid dimensions changed")
    binned = grid * cell + (cell - 1) / 2 + geometry["origin"]
    shape = np.array(gaia["field"]["shape"])
    affine = np.array(gaia["associations"]["affine"])
    signs = np.array(gaia["associations"]["reflection"])
    if abs(np.linalg.det(affine[1:])) < 1:
        raise ValueError("Degenerate astrometric transform")
    image_wcs = WCS(header, naxis=2)

    def sky_for(points):
        projected = ((points - affine[0]) @ np.linalg.inv(affine[1:])) * 1024 + shape / 4
        mirror_center = (shape / 2 - 1) / 2
        projected = (projected - mirror_center) * signs + mirror_center
        native = 2 * projected + 0.5
        return image_wcs.pixel_to_world(*native.T).galactic

    fractions = np.linspace(-0.5, 0.5, 9)
    offsets = np.array([(x, y) for y in fractions for x in fractions])
    sample_sky = sky_for((binned[:, None, :] + offsets * cell).reshape(-1, 2))
    epochs = [("0834_nov2003", "0834o_nov2003"), ("0834_nov2013", "0834o_nov2013")]
    protocol = dict(schema="BKL046_IC1805_IGAPS_SEAM_TEST_V1",
                    axes=["DIFFUSE_BACKGROUND/1", "DIFFUSE_BACKGROUND/3"],
                    geometrySha256=geometry_hash, gaiaSha256=gaia_hash, fields=epochs,
                    confidenceMinimum=80, cellsRequireCommonSites=40, minTraining=8, minValidation=4,
                    models=["none", "offset", "plane"], maxCondition=100,
                    fitTarget="Cellwise median of sky-aligned pointed minus offset values. Fit the same model to each training partition, including for synthetic sensitivity.",
                    holdout="Two checkerboard directions and lower/upper quartile edge holdout on each axis. Keep insufficient partitions.",
                    fixedStellarFitSha256="abc3f03b4db0c72b418758ced3acc93a7a1a693df5f9ecffad64bd952948e2e2",
                    confidenceReceiptSha256="94999d60422202ab0be2c9399744254c82171afbe84a65726a6177a0da66bf48",
                    frameReceipts=["d2d13578812ca6d6d629b2380dfd24a770e934d5169d08cf8fea841fe796f865",
                                   "9f2f44db691c31316754735e2036c85250802210b9dd819a4c51afd68fa63b54"],
                    comparisons=["Halpha only", "Halpha minus same epoch frozen scalar times r"],
                    sampling="81 sites per cell, nearest pixel, 11-by-11 median, confidence >=80 throughout, exclude samples within 10 arcsec of a Gaia source. Reject values at >=80 percent of detector saturation.",
                    injection=dict(peak=2, sigmaCells=[0.8,2.5], rToHalphaNormalizedAmplitude=[0.,.025,.05],
                        scope="Same positive diffuse sky in both pointings. Smooth added field constant at scale of each 11x11 sample box. Compare change of the corrected cell median against median of corrected site increments, both on common support. Ratios are a sensitivity bracket, not a calibrated line response."),
                    scope="Relative seam and deterministic sensitivity on two epochs of one pointing pair. No absolute flux claim.")
    freeze(base / "protocollo-finale.json", protocol)
    if digest(catalog) != gaia["inputs"]["catalog"]:
        raise ValueError("Gaia catalog changed")
    with catalog.open(newline="", encoding="utf-8-sig") as stream:
        stars = list(csv.DictReader(stream))
    positions = SkyCoord([float(r["ra"]) for r in stars], [float(r["dec"]) for r in stars],
                         unit="deg",frame="icrs").cartesian.xyz.value.T
    locations = sample_sky.icrs.cartesian.xyz.value.T
    clear = np.concatenate([~(chunk @ positions.T > np.cos(np.deg2rad(10/3600))).any(axis=1)
                            for chunk in np.array_split(locations, 64)])
    maps = checked_json(upstream/"acquisizione-confmap.json", protocol["confidenceReceiptSha256"])
    fit_receipt = checked_json(original/"riscontro-verificato.json", protocol["fixedStellarFitSha256"])
    coeff = fit_receipt["coefficients"]
    first, second = [checked_json(root/"acquisizione.json", pin)
                     for root,pin in zip((independent,original),protocol["frameReceipts"],strict=True)]
    rows = [(root,row) for root, receipt in ((independent,first),(original,second))
            for row in receipt if row["field"] in {v for pair in epochs for v in pair}
            and row["band"] in ("halpha","r_i")]
    if len(rows) != 28:
        raise ValueError("Unexpected number of seam frames")
    yy,xx = np.meshgrid(np.arange(-5,6),np.arange(-5,6),indexing="ij")
    frames = {}
    for map_id,group in groupby(sorted(rows,key=lambda p:p[1]["confmap"]),key=lambda p:p[1]["confmap"]):
        map_receipt = maps[map_id]
        map_path = upstream/"confmap"/map_receipt["file"]
        if digest(map_path) != map_receipt["sha256"]:
            raise ValueError("Confidence file changed")
        with fits.open(map_path,memmap=False) as conf:
            for root,row in group:
                p = root/row["file"]
                if digest(p) != row["sha256"]:
                    raise ValueError(f"Science frame changed: {p}")
                with fits.open(p,memmap=False) as hdus:
                    image = image_hdu(hdus)
                    h,data = image.header,image.data
                    q = conf[row["ccd"]]
                    if (h["RUN"] != row["run"] or h["IMAGEID"] != row["ccd"]
                            or h["CCDNAME"] != q.header["CCDNAME"] or q.data.shape != data.shape
                            or h["FLUXCAL"] != "IGAPS-UNIFORM"):
                        raise ValueError(f"Frame identity differs: {p}")
                    sites = np.column_stack(WCS(h,naxis=2).world_to_pixel(sample_sky))
                    ok = clear & (sites >= 6).all(axis=1) & (sites < np.array(data.shape[::-1])-6).all(axis=1)
                    sel = np.flatnonzero(ok)
                    x,y = np.rint(sites[sel]).astype(int).T
                    indices = (y[:,None,None]+yy,x[:,None,None]+xx)
                    box,quality = data[indices],q.data[indices]
                    keep = (quality >= 80).all(axis=(1,2)) & np.isfinite(box).all(axis=(1,2)) & (
                        box < .8*h["SATURATE"]).all(axis=(1,2))
                    arr = frames.setdefault((row["field"],row["band"]),np.full(len(clear),np.nan))
                    if np.isfinite(arr[sel[keep]]).any():
                        raise ValueError("Duplicated CCD samples")
                    arr[sel[keep]] = np.median(box[keep],axis=(1,2))*10**(-.4*(h["PHOTZP"]-25))

    trials = []
    for pointed,offset in epochs:
        h0,r0,h1,r1 = [frames[(f,band)].reshape(len(grid),-1) for f,band in (
            (pointed,"halpha"),(pointed,"r_i"),(offset,"halpha"),(offset,"r_i"))]
        sites = np.isfinite(h0+r0+h1+r1)
        cells = np.flatnonzero(sites.sum(axis=1) >= protocol["cellsRequireCommonSites"])
        g = grid[cells]
        if not len(g):
            raise ValueError("No joint cells")
        split = {"checkerA":g.sum(axis=1)%2==0,"checkerB":g.sum(axis=1)%2==1}
        for axis in (0,1):
            lower,upper = np.quantile(g[:,axis],[.25,.75])
            split[f"axis{axis}Low"] = g[:,axis] <= lower
            split[f"axis{axis}High"] = g[:,axis] >= upper
        design = np.column_stack((np.ones(len(g)), (g-g.mean(axis=0))/max(np.ptp(g,axis=0))))
        center = g.mean(axis=0)
        location = grid[:,None,:] + offsets[None,:,:]
        distances = np.sum((location-center)**2,axis=2)
        def medians(arr):
            return np.array([np.median(arr[c,sites[c]]) for c in cells])
        for label, k in (("halphaOnly",0.),("continuumSubtracted",coeff[offset])):
            a,b = h0-k*r0,h1-k*r1
            observed = medians(a-b)
            results = []
            for name,validation in split.items():
                train = ~validation
                for model,terms in (("none",0),("offset",1),("plane",3)):
                    record = dict(split=name,model=model,fit=int(train.sum()),validation=int(validation.sum()),
                                  state="INSUFFICIENT")
                    results.append(record)
                    if train.sum()<8 or validation.sum()<4:
                        continue
                    matrix = design[:,:terms]
                    condition = np.linalg.cond(matrix[train]) if terms else 1.
                    if not np.isfinite(condition) or condition>100:
                        record["state"]="ILL_CONDITIONED"
                        continue
                    def fit(z):
                        return matrix @ np.linalg.lstsq(matrix[train],z[train],rcond=None)[0]
                    correction = fit(observed)
                    errors = np.abs(observed[validation]-correction[validation])
                    record.update(state="SCORED", condition=float(condition), mae=float(np.median(errors)),
                                  p90=float(np.quantile(errors,.9)), signal=[])
                    for width in protocol["injection"]["sigmaCells"]:
                        signal = 2*np.exp(-distances/(2*width**2))
                        truth = medians(signal)[validation]
                        for ratio in protocol["injection"]["rToHalphaNormalizedAmplitude"]:
                            injected = (1-k*ratio)*signal
                            calibrated = fit(medians((a+injected)-(b+injected)))
                            recovery = medians(b+injected)[validation] + calibrated[validation] - (
                                medians(b)[validation]+correction[validation])
                            corrections = np.zeros(len(grid))
                            corrections[cells] = calibrated-correction
                            sitewise = medians((b+injected)-b+corrections[:,None])[validation]
                            record["signal"].append(dict(sigmaCells=width, rFraction=ratio,
                                sitewiseFluxRecovery=float(sitewise.sum()/truth.sum()),
                                sitewiseRelativeL2=float(np.linalg.norm(sitewise-truth)/np.linalg.norm(truth)),
                                maxAbsFitResponse=float(np.max(np.abs(calibrated-correction))),
                                fluxRecovery=float(recovery.sum()/truth.sum()),
                                shapeRelativeL2=float(np.linalg.norm(recovery-truth)/np.linalg.norm(truth))))
            trials.append(dict(pointed=pointed, offset=offset, variant=label, cells=g.tolist(),
                               k=k, results=results))
    report = dict(schema=protocol["schema"], protocolSha256=digest(base/"protocollo-finale.json"),
                  trials=trials, scientificClosures=0, nativeExecutions=0)
    freeze(base/"riscontro-verificato.json",report)
    print(json.dumps([dict(pair=t["pointed"],variant=t["variant"],cells=len(t["cells"]),
                           results=[{k:v for k,v in r.items() if k!="signal"} for r in t["results"]])
                      for t in trials]))


if __name__ == "__main__":
    main()

