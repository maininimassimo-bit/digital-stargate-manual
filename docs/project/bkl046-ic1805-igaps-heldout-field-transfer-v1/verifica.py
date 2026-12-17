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
    base, parent, geometry_file, gaia_file, capture, catalog, frozen = map(Path, sys.argv[1:])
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
    reference = checked_json(frozen, "abc3f03b4db0c72b418758ced3acc93a7a1a693df5f9ecffad64bd952948e2e2")
    peers = [("0834_nov2003", "0834_nov2013"), ("0840_aug2013", "0840_oct2014"),
             ("0842o_nov2003", "0842o_nov2013")]
    protocol = dict(schema="BKL046_IC1805_IGAPS_FIELD_TRANSFER_V1",
                    axes=["DIFFUSE_BACKGROUND/1", "DIFFUSE_BACKGROUND/3"],
                    fieldPairs=peers, gaiaCatalogSha256=gaia["inputs"]["catalog"],
                    geometrySha256=geometry_hash, gaiaReceiptSha256=gaia_hash,
                    frozenFitSha256=digest(frozen), confidenceMinimum=80,
                    magnitudeInterval=[13, 18], isolationRadiusArcsec=10,
                    apertureRadiusPixels=12, skyAnnulusPixels=[18, 25],
                    saturationFraction=0.8, minimumApertureSignalToSkyNoise=20,
                    scaleReferenceZP=25, diffuseMedianBoxPixels=11,
                    diffuseGaiaExclusionArcsec=10, diffuseMinCommonSamplesPerCell=40,
                    fitPartition="Only Gaia IDs with odd first SHA256 byte. Both frozen fits used only even IDs.",
                    fitUse="Apply each frozen coefficient and color model to all 6 visits. No fit to test fields or test IDs.",
                    diffuseUse="For each repeat compare Halpha alone and subtract the same frozen scalar across both visits. Compare cell medians on identical common sites after centering each visit. Color model remains stellar.",
                    scope="External validation of stellar transfer and sensitivity of relative diffuse structure. The pointing of 0834 is offset from the training field 0834o. Fields can overlap geometrically. No scope extension to certified diffuse flux.")
    freeze(base / "protocollo.json", protocol)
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
    use = np.flatnonzero(useful & isolation & ~fit)
    points = sample_sky.icrs.cartesian.xyz.value.T
    clear = np.concatenate([~(p @ xyz.T > np.cos(np.deg2rad(10 / 3600))).any(axis=1)
                            for p in np.array_split(points, 64)])
    map_receipts = json.loads((parent / "acquisizione-confmap.json").read_bytes())
    images = json.loads((base / "acquisizione.json").read_bytes())
    if len(images) != 54:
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

    train_names = ("0834o_nov2003", "0834o_nov2013")
    external_stars = set()
    tables = []
    for target in sorted(hboxes):
        v = hboxes[target]
        available = np.array(sorted(set.intersection(*(set(v[k]) for k in ("halpha", "r_i", "i")))), dtype=int)
        if len(available) and fit[available].any():
            raise ValueError(f"Training leakage: {target}")
        external_stars.update(available.tolist())
        ha,r,i = [np.array([v[band][star] for star in available]) for band in ("halpha", "r_i", "i")]
        truth = ha/r
        c = -2.5 * np.log10(r/i)
        for source in train_names:
            const = reference["coefficients"][source]
            origin = reference["colorDiagnostics"][f"{source}->{source}"]
            lo,hi = origin["trainingColorInterval"]
            supported = (c >= lo) & (c <= hi)
            row = dict(source=source, target=target, allHeldout=len(available),
                       withinTrainingColors=int(supported.sum()), apertureCountByBand={k:len(x) for k,x in v.items()},
                       state="INSUFFICIENT")
            if supported.sum() >= 20:
                y = truth[supported]
                a,b = origin["coefficientsNaturalLog"]
                pred = np.exp(a + b*c[supported])
                color_error, scalar_error = np.abs(pred/y-1), np.abs(const/y-1)
                row.update(state="SCORED", scalar=np.quantile(scalar_error,[.5,.9]).tolist(),
                           color=np.quantile(color_error,[.5,.9]).tolist(),
                           pairedMedianDifference=float(np.median(color_error - scalar_error)))
            tables.append(row)

    diffuse_tables = []
    for left,right in peers:
        h0,r0,h1,r1 = [diffuse[(field, band)] for field,band in (
            (left,"halpha"), (left,"r_i"), (right,"halpha"), (right,"r_i"))]
        sites = np.isfinite(h0+r0+h1+r1).reshape(len(grid),-1)
        cells = np.flatnonzero(sites.sum(axis=1) >= protocol["diffuseMinCommonSamplesPerCell"])
        row = dict(first=left, second=right, cells=grid[cells].tolist(),
                   commonCounts=sites.sum(axis=1)[cells].tolist(), state="INSUFFICIENT")
        if len(cells) >= 5:
            def compare(a, b):
                arrays = [v.reshape(len(grid),-1) for v in (a,b)]
                v0,v1 = [np.array([np.median(v[c,sites[c]]) for c in cells]) for v in arrays]
                v0,v1 = v0-np.median(v0),v1-np.median(v1)
                return dict(pearson=float(np.corrcoef(v0,v1)[0,1]), slope=float((v0@v1)/(v0@v0)),
                            medianAbsCenteredDifference=float(np.median(np.abs(v0-v1))))
            row.update(state="SCORED", HalphaOnly=compare(h0,h1), frozenScalar={
                source:compare(h0-reference["coefficients"][source]*r0,
                               h1-reference["coefficients"][source]*r1) for source in train_names})
        diffuse_tables.append(row)
    report = dict(schema=protocol["schema"], uniqueHeldoutStars=len(external_stars), comparisons=tables,
                  diffuse=diffuse_tables, frameReceiptSha256=digest(base/"acquisizione.json"),
                  upstreamConfidenceSha256=digest(parent/"acquisizione-confmap.json"),
                  protocolSha256=digest(base/"protocollo.json"), scienceClosures=0, nativeExecutions=0)
    freeze(base / "riscontro.json", report)
    print(json.dumps(report))


if __name__ == "__main__":
    main()

