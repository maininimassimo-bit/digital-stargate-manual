import csv
from collections import defaultdict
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
from astropy.time import Time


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
    base, parent, geometry_file, gaia_file, capture, catalog = map(Path, sys.argv[1:])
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
    protocol = dict(schema="BKL046_IC1805_IGAPS_STELLAR_TRANSFER_V1",
                    axes=["DIFFUSE_BACKGROUND/1", "DIFFUSE_BACKGROUND/3"],
                    fields=["0834o_nov2003", "0834o_nov2013"],
                    gaiaCatalogSha256=gaia["inputs"]["catalog"], geometrySha256=geometry_hash,
                    gaiaReceiptSha256=gaia_hash, confidenceMinimum=80,
                    magnitudeInterval=[13, 18], isolationRadiusArcsec=10,
                    apertureRadiusPixels=12, skyAnnulusPixels=[18, 25],
                    saturationFraction=0.8, minimumApertureSignalToSkyNoise=20,
                    scaleReferenceZP=25, diffuseMedianBoxPixels=11,
                    diffuseGaiaExclusionArcsec=10, diffuseMinCommonSamplesPerCell=40,
                    fitPartition="SHA256 of Gaia source ID, low bit of first byte; fit and validation never swap for evaluation",
                    colorDiagnostic="Exploratory OLS of log(Halpha/r) on r-i using training stars only; compare at the same validation stars within the training color interval. Do not apply color model to diffuse estimates.",
                    scope="Two-epoch relative stellar continuum transfer and centered diffuse residual sensitivity. No absolute background, color or emission throughput certification.")
    freeze(base / "protocollo-finale.json", protocol)
    if digest(catalog) != protocol["gaiaCatalogSha256"]:
        raise ValueError("Gaia catalog changed")
    with catalog.open(newline="", encoding="utf-8-sig") as stream:
        stars = list(csv.DictReader(stream))
    def numbers(key):
        return np.array([float(r[key]) if r[key] else np.nan for r in stars])
    ids = np.array([r["source_id"] for r in stars])
    mag, color, ra, dec = map(numbers, ("phot_g_mean_mag", "bp_rp", "ra", "dec"))
    pmra, pmdec, ref = map(numbers, ("pmra", "pmdec", "ref_epoch"))
    pos = SkyCoord(ra, dec, unit="deg", frame="icrs")
    fit = np.array([sha256(key.encode()).digest()[0] % 2 == 0 for key in ids])
    useful = np.isfinite(color + pmra + pmdec + ref) & (mag >= 13) & (mag <= 18)

    # Use dot products in small blocks to avoid keeping a full catalog distance matrix.
    xyz = pos.cartesian.xyz.value.T
    isolation = np.zeros(len(ids), dtype=bool)
    for ids_block in np.array_split(np.flatnonzero(useful), 16):
        if len(ids_block):
            overlap = xyz[ids_block] @ xyz.T > np.cos(np.deg2rad(10 / 3600))
            isolation[ids_block] = overlap.sum(axis=1) == 1
    use = np.flatnonzero(useful & isolation)
    points = sample_sky.icrs.cartesian.xyz.value.T
    clear = np.concatenate([~(p @ xyz.T > np.cos(np.deg2rad(10 / 3600))).any(axis=1)
                            for p in np.array_split(points, 64)])
    map_receipts = json.loads((parent / "acquisizione-confmap.json").read_bytes())
    images = json.loads((base / "acquisizione.json").read_bytes())
    if len(images) != 24:
        raise ValueError("Repeat frame inventory changed")
    hboxes = defaultdict(dict)
    diffuse = {}
    delta = np.arange(-25, 26)
    oy, ox = np.meshgrid(delta, delta, indexing="ij")
    small_y, small_x = np.meshgrid(np.arange(-5, 6), np.arange(-5, 6), indexing="ij")
    rows = sorted(images, key=lambda r: r["confmap"])
    for map_id, group in groupby(rows, key=lambda r: r["confmap"]):
        mr = map_receipts[map_id]
        map_path = parent / "confmap" / mr["file"]
        if digest(map_path) != mr["sha256"]:
            raise ValueError(f"Confidence map changed: {map_id}")
        with fits.open(map_path, memmap=False) as confidence_map:
            for row in group:
                p = base / row["file"]
                if digest(p) != row["sha256"]:
                    raise ValueError(f"Frame changed: {p}")
                with fits.open(p, memmap=False) as hdus:
                    hdu = image_hdu(hdus)
                    h, data = hdu.header, hdu.data
                    conf = confidence_map[row["ccd"]]
                    if (h["RUN"] != row["run"] or h["IMAGEID"] != row["ccd"]
                        or h["CCDNAME"] != conf.header["CCDNAME"]
                        or h["FLUXCAL"] != "IGAPS-UNIFORM" or conf.data.shape != data.shape):
                        raise ValueError(f"Frame identity changed: {p}")
                    wcs = WCS(h, naxis=2)
                    dt = Time(h["MJD-OBS"], format="mjd").jyear - ref[use]
                    propagated = SkyCoord(ra[use] + pmra[use] * dt / (3.6e6 * np.cos(np.deg2rad(dec[use]))),
                                          dec[use] + pmdec[use] * dt / 3.6e6,
                                          unit="deg", frame="icrs")
                    coords = np.column_stack(wcs.world_to_pixel(propagated))
                    saturate = .8 * h["SATURATE"]
                    scale = 10 ** (-.4 * (h["PHOTZP"] - 25))
                    current = hboxes[row["field"]].setdefault(row["band"], {})
                    for star, (x, y) in zip(use, coords, strict=True):
                        if not (26 <= x < data.shape[1] - 26 and 26 <= y < data.shape[0] - 26):
                            continue
                        cx, cy = round(x), round(y)
                        rr = (ox + cx - x)**2 + (oy + cy - y)**2
                        ap, bg = rr <= 12**2, (rr >= 18**2) & (rr <= 25**2)
                        box, q = data[cy+oy,cx+ox], conf.data[cy+oy,cx+ox]
                        if not (np.isfinite(box[ap]).all() and (q[ap] >= 80).all()
                                and (box[ap] < saturate).all()):
                            continue
                        annulus = box[bg & (q >= 80) & np.isfinite(box) & (box < saturate)]
                        if len(annulus) < .9 * int(bg.sum()):
                            continue
                        sky = np.median(annulus)
                        noise = 1.4826 * np.median(np.abs(annulus - sky))
                        net = float(np.sum(box[ap].astype(float) - sky))
                        if net > 0 and noise > 0 and net >= 20 * noise * ap.sum()**.5:
                            if star in current:
                                raise ValueError(f"Duplicate aperture in visit band: {star}")
                            current[star] = net * scale

                    if row["band"] == "i":
                        continue
                    coords = np.column_stack(wcs.world_to_pixel(sample_sky))
                    good = clear & (coords >= 6).all(axis=1) & (
                        coords < np.array(data.shape[::-1]) - 6).all(axis=1)
                    sel = np.flatnonzero(good)
                    x, y = np.rint(coords[sel]).astype(int).T
                    xx, yy = x[:,None,None] + small_x, y[:,None,None] + small_y
                    box, q = data[yy,xx], conf.data[yy,xx]
                    usable = (q >= 80).all(axis=(1,2)) & np.isfinite(box).all(axis=(1,2)) & (
                        box < saturate).all(axis=(1,2))
                    d = diffuse.setdefault((row["field"], row["band"]), np.full(len(clear), np.nan))
                    if np.isfinite(d[sel[usable]]).any():
                        raise ValueError("Conflicting diffuse samples between CCDs")
                    d[sel[usable]] = np.median(box[usable], axis=(1,2)) * scale

    fields = protocol["fields"]
    common = sorted(set.intersection(*(set(hboxes[field][band]) for field in fields for band in ("halpha", "r_i", "i"))))
    common = np.array(common, dtype=int)
    train = fit[common]
    if min(int(train.sum()), int((~train).sum())) < 20:
        raise ValueError("Insufficient common stellar calibration or heldout sample")
    values = {field: {band: np.array([hboxes[field][band][s] for s in common])
                      for band in ("halpha", "r_i", "i")} for field in fields}
    ratios = {field: v["halpha"]/v["r_i"] for field,v in values.items()}
    scales = {field: float(np.median(ratios[field][train])) for field in fields}
    metrics = {}
    for source in fields:
        for target in fields:
            err = np.abs(scales[source]/ratios[target][~train] - 1)
            metrics[f"{source}->{target}"] = dict(median=float(np.median(err)), p90=float(np.quantile(err,.9)))
    color_models = {}
    stellar_colors = {field: -2.5 * np.log10(v["r_i"] / v["i"])
                      for field, v in values.items()}
    for source in fields:
        c = stellar_colors[source][train]
        design = np.column_stack([np.ones(len(c)), c])
        fit_color, _, rank, _ = np.linalg.lstsq(design, np.log(ratios[source][train]), rcond=None)
        if rank != 2:
            raise ValueError("Degenerate stellar color fit")
        support = [float(c.min()), float(c.max())]
        for target in fields:
            ct = stellar_colors[target][~train]
            within = (ct >= support[0]) & (ct <= support[1])
            if int(within.sum()) < 20:
                raise ValueError("Insufficient validation stars inside training color interval")
            truth = ratios[target][~train][within]
            pred = np.exp(fit_color[0] + fit_color[1] * ct[within])
            scalar = np.abs(scales[source]/truth - 1)
            err = np.abs(pred/truth - 1)
            color_models[f"{source}->{target}"] = dict(
                heldoutWithinTrainingColors=int(within.sum()), trainingColorInterval=support,
                coefficientsNaturalLog=fit_color.tolist(),
                colorFractionalQuantiles=np.quantile(err,[.5,.9]).tolist(),
                scalarFractionalQuantilesSameStars=np.quantile(scalar,[.5,.9]).tolist())
    h0,h1 = [diffuse[(field,"halpha")] for field in fields]
    r0,r1 = [diffuse[(field,"r_i")] for field in fields]
    ideal = np.isfinite(h0+r0+h1+r1).reshape(len(grid),-1)
    cells = np.flatnonzero(ideal.sum(axis=1) >= protocol["diffuseMinCommonSamplesPerCell"])
    if len(cells) < 5:
        raise ValueError("Insufficient diffuse comparison support")
    def cell_medians(vector):
        table = vector.reshape(len(grid),-1)
        return np.array([np.median(table[c, ideal[c]]) for c in cells])
    def compare(a,b):
        a,b = [cell_medians(v) for v in (a,b)]
        a,b = a-np.median(a),b-np.median(b)
        return dict(pearson=float(np.corrcoef(a,b)[0,1]), slope=float((a@b)/(a@a)),
                    medianAbsCenteredDifference=float(np.median(np.abs(a-b))),
                    fullCenteredRanges=[float(np.ptp(a)),float(np.ptp(b))])
    residuals = {"HalphaOnly":compare(h0,h1), "ownStellarScale":compare(
        h0-scales[fields[0]]*r0,h1-scales[fields[1]]*r1),
        "exchangedStellarScale":compare(h0-scales[fields[1]]*r0,h1-scales[fields[0]]*r1)}
    report = dict(schema=protocol["schema"], protocolSha256=digest(base / "protocollo-finale.json"), commonCalibrators=len(common), trainingStars=int(train.sum()),
                  heldoutStars=int((~train).sum()), coefficients=scales, heldoutFractionalErrors=metrics,
                  stellarEpochRatioChangeHeldout=np.quantile(ratios[fields[1]][~train] / ratios[fields[0]][~train],
                                                           [.1,.5,.9]).tolist(),
                  diffuseCells=grid[cells].tolist(), commonDiffuseCounts=ideal.sum(axis=1)[cells].tolist(),
                  diffuseComparison=residuals, colorDiagnostics=color_models, frameReceiptSha256=digest(base/"acquisizione.json"),
                  confidenceReceiptSha256=digest(parent/"acquisizione-confmap.json"), nativeExecutions=0,
                  scienceClosures=0)
    freeze(base / "riscontro-verificato.json", report)
    print(json.dumps(report))


if __name__ == "__main__":
    main()

