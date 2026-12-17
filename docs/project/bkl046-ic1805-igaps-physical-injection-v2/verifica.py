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
    base, original, independent, upstream, geometry_file, gaia_file, capture, catalog, response, previous = map(Path, sys.argv[1:])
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
    spectro = checked_json(response,"aec28c002b712a802e463d323c73a4bbcdf03c4e3d3d92aeeeaf0235e0aebb38")
    seam = checked_json(previous,"16066c5ebab6e1e16e9f2c77561ca6fc98d95bde2246abed78ef39466d48a254")
    pure = spectro["HalphaOnly"]
    minimum = min(row["qRange"]["min"] for row in pure.values())
    maximum = max(row["qRange"]["max"] for row in pure.values())
    nominal = pure["IGAPSRoundedSystemMoments"]["nominal"]["rToHalpha"]
    protocol = dict(schema="BKL046_IC1805_IGAPS_INJECTION_LEAKAGE_V2",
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
                    responseSha256=digest(response), seamSha256=digest(previous),
                    injection=dict(peak=2,sigmaCells=[.8,2.5],
                        qMinimum=minimum,qNominal=nominal,qMaximum=maximum,
                        scenarios=["nominal","opposedQGradients","opposedQAndNarrowSensitivity"],
                        methods=["subtractOnly","correctFrozenLineResponse"],
                        scope="Recover increments on common samples after refit. The last scenario varies the narrow-band relative throughput by up to 2 percent as a stress test, not as a field measurement. No fitted coefficient uses injected truth."),
                    criteria=dict(relativePositiveSignalSum=.05,relativeL2=.05),
                    scope="Digital injections over observed sample medians, not calibrated flux or native execution.")
    freeze(base / "protocollo.json", protocol)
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

    prior = {(t["pointed"],t["variant"]):t for t in seam["trials"]}
    records = []
    for pointed,offset in epochs:
        h0,r0,h1,r1 = [frames[(f,band)].reshape(len(grid),-1) for f,band in (
            (pointed,"halpha"),(pointed,"r_i"),(offset,"halpha"),(offset,"r_i"))]
        observed_support = np.isfinite(h0+r0+h1+r1)
        cells = np.flatnonzero(observed_support.sum(axis=1)>=protocol["cellsRequireCommonSites"])
        g = grid[cells]
        previous_field = prior[pointed,"continuumSubtracted"]
        if g.tolist()!=previous_field["cells"]:
            raise ValueError("New experiment differs from prior common support")
        k = coeff[offset]
        split = {"checkerA": g.sum(axis=1)%2==0,"checkerB": g.sum(axis=1)%2==1}
        for axis in (0,1):
            lower,upper = np.quantile(g[:,axis],[.25,.75])
            split[f"axis{axis}Low"] = g[:,axis]<=lower
            split[f"axis{axis}High"] = g[:,axis]>=upper
        design = np.column_stack((np.ones(len(g)),(g-g.mean(axis=0))/max(np.ptp(g,axis=0))))
        location = grid[:,None,:] + offsets[None,:,:]
        dist = np.sum((location-g.mean(axis=0))**2,axis=2)
        lo,hi = float(g[:,0].min())-.5,float(g[:,0].max())+.5
        frac = np.clip((location[:,:,0]-lo)/(hi-lo),0,1)
        qleft = minimum + (maximum-minimum)*frac
        qright = maximum - (maximum-minimum)*frac
        cases = {
            "nominal": (nominal,nominal,1.,1.),
            "opposedQGradients":(qleft,qright,1.,1.),
            "opposedQAndNarrowSensitivity":(qleft,qright,1+.02*(2*frac-1),1-.02*(2*frac-1))}
        def medians(table):
            return np.array([np.median(table[c,observed_support[c]]) for c in cells])
        for name,valid in split.items():
            train=~valid
            for model,terms in (("none",0),("offset",1),("plane",3)):
                baseline = next(r for r in previous_field["results"] if r["split"]==name and r["model"]==model)
                if baseline["state"]!="SCORED":
                    continue
                if (int(train.sum()),int(valid.sum()))!=(baseline["fit"],baseline["validation"]):
                    raise ValueError("Prior fold sizes differ")
                matrix=design[:,:terms]
                def fit(values):
                    if terms==0:
                        return np.zeros(len(g))
                    return matrix@np.linalg.lstsq(matrix[train],values[train],rcond=None)[0]
                a,b=h0-k*r0,h1-k*r1
                observed=medians(a-b)
                correction=fit(observed)
                if not np.isclose(np.median(np.abs(observed[valid]-correction[valid])),baseline["mae"],
                                  rtol=0,atol=1e-10):
                    raise ValueError("Prior seam score differs")
                target=cells[valid]
                common=observed_support[target]
                for width in protocol["injection"]["sigmaCells"]:
                    injected=2*np.exp(-dist/(2*width**2))
                    truth=injected[target][common]
                    for scenario,(q0,q1,hgain0,hgain1) in cases.items():
                        a2=a+(1-k*q0)*hgain0*injected
                        b2=b+(1-k*q1)*hgain1*injected
                        fit_response=fit(medians(a2-b2))-correction
                        increments=((b2-b)[target]+fit_response[valid,None])[common]
                        uncorrected = increments.sum()/truth.sum()
                        if scenario=="nominal" and abs(uncorrected-(1-k*nominal))>1e-11:
                            raise ValueError("Nominal analytical control differs")
                        for method,scale in (("subtractOnly",1),("correctFrozenLineResponse",1/(1-k*nominal))):
                            estimate=increments*scale
                            integral=float(estimate.sum()/truth.sum())
                            error=float(np.linalg.norm(estimate-truth)/np.linalg.norm(truth))
                            records.append(dict(epoch=pointed,model=model,split=name,sigmaCells=width,
                                scenario=scenario,method=method,sites=len(truth),recoveredSum=integral,
                                relativeL2=error,passes=abs(integral-1)<=.05 and error<=.05,
                                maxAbsSeamFitResponse=float(np.max(np.abs(fit_response)))))
    summary={}
    for scenario in cases:
        summary[scenario]={}
        for method in protocol["injection"]["methods"]:
            rows=[r for r in records if r["scenario"]==scenario and r["method"]==method]
            summary[scenario][method]=dict(cases=len(rows), passes=sum(r["passes"] for r in rows),
                recovery=[min(r["recoveredSum"] for r in rows),max(r["recoveredSum"] for r in rows)],
                worstRelativeL2=max(r["relativeL2"] for r in rows))
    report=dict(schema=protocol["schema"],protocolSha256=digest(base/"protocollo.json"),
                nativeExecutions=0,scienceClosures=0,summary=summary,records=records)
    freeze(base/"riscontro.json",report)
    print(json.dumps(summary))


if __name__=="__main__":
    main()

