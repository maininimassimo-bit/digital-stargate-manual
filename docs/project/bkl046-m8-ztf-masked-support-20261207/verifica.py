"""Measure overlapping native masks and nominal 4 arcsec support in M8."""
import ast
from collections import Counter
import csv
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys

ROOT = Path("O:/")
RAW_PINS = {
    "20180708281250-mskimg.fits": "b023f67d71c557d8c7becbb71f36e9d77bef4ab5ef74fc44238f4d08810e6a9c",
    "20180708281250-sciimg.fits": "4ae0d0c44828ccde55767c67e437030faf3388e51c011d491668defd041e1677",
    "20180709292708-mskimg.fits": "94a28e8ebbffcfafc175a07452b21ab4c49d6c58daf4d7973e203e430341487b",
    "20180709292708-sciimg.fits": "7e23e0474a2152880be98119b3e01d8b060599cc0b610390fdb04c2870984954",
    "20180731226829-mskimg.fits": "155f198dd548cbca45e74e8db488cc9545e8e3e52f46e9e1ab0bbf166194d315",
    "20180731226829-sciimg.fits": "56389ce7d597eaf2833da9383f4d5f778d0e7e3abbd0cc7dd98adc308b9bafba",
    "20190504482118-mskimg.fits": "5aa9ab68a5f4789b8a7c33d80efc706b6bba3b23df8a436adb35eca28c807b05",
    "20190504482118-sciimg.fits": "0dab1c780cad5b096004a9f36fc133ae56ce32c288c7e2949a8072638c5004ca",
    "20190804263958-mskimg.fits": "c25ff057df966dbb8accac0120b57c722188387fef8818359995ab7543e16ab1",
    "20190804263958-sciimg.fits": "7488d4838ad9c74c95229748daf4fe747e4a6042b591594d1fcf1fad78108233",
    "20190817230914-mskimg.fits": "f7f07ba58f8a1ded4a88f7ae7f9e1481feb1311176aa49d04034bff885589b18",
    "20190817230914-sciimg.fits": "bfc381b59c758ed4bd5504d452c0c77bf3fa993f4cd637c8e5a8d1292bac1602",
}
PINS = {
    "BKL046-M8-Trisurvey-Copertura-20261207/irsa.csv": "3cc610826839d91a57ca2b7428df9ee499962120ee7655ed13dde571d06ecea6",
    "BKL046-M8-Pesi-Pixel-20261207/campioni.npz": "4af0e7d20184abe7222348433f625e755804aef00008a137f0c374546a609e90",
    "BKL046-M8-M20-Gaia-v1/catalog-pilot/catalog.csv": "047755c2b8a373538a11703caf8c5d2d864aba64390f62e6c79d4fa8bab76e69",
    "BKL046-ZTF-Flat-Substitution-20261207/misura.py": "596acfaebc8a18c52d72fd8eb1d1769cde4bd0bcc76a8c2e599e4716925a59ca",
    "BKL046-ZTF-M20-PS1-PSF-20261207/misura.py": "3b8631cbc9c986ec55d6db4dcd4bb630a5f3c335f459ace806d43da28c7ccce6",
    "BKL046-M20-Copertura-Sei-Visite-20261207/verifica.py": "a3b52c9444632153316357128fdeee10e6cc88bd683939432ea90f5b2e192e9d",
    "BKL046-M8-M20-SHASSA-riferimento-v1/119.sm.fits.gz": "eab13658077e233337c4ddb2f973a124503ec460205fc7cb49d2df7dbd01114a",
    "BKL046-M8-M20-SHASSA-riferimento-v1/153.sm.fits.gz": "8441f1c58a9b5fef062a6475a2a0b4b420e44df521ca0c3a46e78d75651c019f",
}
sys.path.insert(0, str(ROOT / "BKL046-ACS-WFC-runtime-7.2.0"))
import numpy as np
from astropy import units as units
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(name):
    value = (ROOT / name).read_bytes()
    need(sha256(value).hexdigest() == PINS[name], name)
    return value


def load_code(name):
    source = pinned(name)
    scope = {'__name__': 'pinned_dependency'}
    exec(compile(source, str(ROOT / name), 'exec'), scope)
    return scope


def catalog():
    """Deterministic, local Gaia selection with a bright-neighbour screen."""
    name = "BKL046-M8-M20-Gaia-v1/catalog-pilot/catalog.csv"
    rows = list(csv.DictReader(StringIO(pinned(name).decode("utf-8-sig"))))
    sky = SkyCoord([float(r["ra"]) for r in rows], [float(r["dec"]) for r in rows], unit="deg")
    distance = sky.separation(SkyCoord(270.9041666667, -24.3866666667, unit="deg")).deg
    neighbours = sky[distance < .37]
    chosen = []
    for row, coord, sep in zip(rows, sky, distance, strict=True):
        if sep >= .32 or not 11.5 <= float(row["phot_g_mean_mag"]) < 15:
            continue
        if np.count_nonzero(coord.separation(neighbours).arcsec < 10) != 1:
            continue
        if not (row["pmra"] and row["pmdec"]):
            continue
        chosen.append((row, coord))
    return chosen


def measure_pair(root, ref, row, stars, sky, sample, align, shape):
    files = {kind: (root / f"{ref}-{kind}.fits").read_bytes() for kind in ("sciimg", "mskimg")}
    with fits.open(BytesIO(files["sciimg"]), memmap=False) as ff, fits.open(BytesIO(files["mskimg"]), memmap=False) as mf:
        ff.verify("exception")
        mf.verify("exception")
        image, h = ff[0].data, ff[0].header
        mask, m = mf[0].data, mf[0].header
        name = f"ztf_{ref}_000282_zr_c07_o.fits"
        need(h["ORIGNAME"] == m["ORIGNAME"] == name and h["FILTER"] == "ZTF_r"
             and h["EXPTIME"] == 30 and h["CCDID"] == 7 and h["QID"] == 2
             and mask.dtype.kind in "ui" and abs(h["OBSJD"] - m["OBSJD"]) < 1e-8
             and abs(h["OBSJD"] - float(row["obsjd"])) < 1e-7, "FITS_IDENTITY")
        if all(a <= b for a,b in zip(mask.shape,image.shape,strict=True)):
            x, y, error = align(h, m, mask.shape, WCS, np)
            x0, y0 = -x, -y
            dq = np.full(image.shape, 65535, dtype=np.uint16)
            dq[y:y + mask.shape[0], x:x + mask.shape[1]] = mask
        else:
            x0, y0, error = align(m, h, image.shape, WCS, np)
            dq = mask[y0:y0 + image.shape[0], x0:x0 + image.shape[1]]
        need(image.shape == dq.shape and error <= .001, "MASK_WCS")
        projection = WCS(h).celestial
        widths, rejected = [], Counter()
        years = (float(row["obsjd"]) - 2457388.5) / 365.25
        for star, center in stars:
            coord = center.spherical_offsets_by(float(star["pmra"]) * years / 3600000 * units.deg,
                                                float(star["pmdec"]) * years / 3600000 * units.deg)
            result, reason = shape(image, projection, coord,
                                   lambda u,v: (dq[v,u].astype(np.uint16) & (65535 ^ 2050)) == 0)
            if reason:
                rejected[reason] += 1
            else:
                widths.append(result["momentGaussianEquivalentFwhmArcsec"])
        record = {"reference": ref, "bytes": {k: len(v) for k,v in files.items()},
                  "sha256": {k: sha256(v).hexdigest() for k,v in files.items()},
                  "scienceShape": list(image.shape), "maskShape": list(mask.shape),
                  "maskOffsetPixel": [x0, y0], "maskWcsMaxErrorArcsec": error,
                  "acceptedStars": len(widths), "rejectedStars": dict(rejected)}
        if len(widths) < 40:
            return dict(record, qualified=False, reason="PSF_SUPPORT"), None
        quantiles = np.percentile(widths, [10, 50, 90]).tolist()
        record["stellarFwhmP10P50P90Arcsec"] = quantiles
        if quantiles[1] >= 4:
            return dict(record, qualified=False, reason="TARGET_SMALLER_THAN_NATIVE"), None
        scale = float(np.sqrt(np.prod(proj_plane_pixel_scales(projection)))) * 3600
        x, y = projection.world_to_pixel(sky)
        finite = np.isfinite(x) & np.isfinite(y)
        u, v = (np.rint(np.where(finite, z, 0)).astype(int) for z in (x,y))
        inside = finite & (u >= 0) & (u < image.shape[1]) & (v >= 0) & (v < image.shape[0])
        flux = sample(np, image, dq, u, v, inside, scale, quantiles[1] / 2.3548200450309493 / scale)
        return dict(record, qualified=True, projectedSamples=int(inside.sum()), acceptedSamples=int(np.isfinite(flux).sum())), np.isfinite(flux)


def shassa_slots(field, sky):
    import gzip
    name = f"BKL046-M8-M20-SHASSA-riferimento-v1/{field}.sm.fits.gz"
    with fits.open(BytesIO(gzip.decompress(pinned(name)))) as ff:
        data, header = ff[0].data, ff[0].header
        need(header["BUNIT"] == "dR", "SHASSA_UNIT")
        x, y = WCS(header, fix=False).celestial.world_to_pixel(sky[:,12])
        slots = {}
        for i, (a,b) in enumerate(zip(x,y,strict=True)):
            if np.isfinite([a,b]).all():
                u,v = round(a),round(b)
                if 0 <= u < data.shape[1] and 0 <= v < data.shape[0] and np.isfinite(data[v,u]):
                    slots[i] = (u,v)
        return slots


def main(raw_dir, output):
    csv_bytes = pinned("BKL046-M8-Trisurvey-Copertura-20261207/irsa.csv")
    meta = {r["filefracday"]:r for r in csv.DictReader(StringIO(csv_bytes.decode("utf-8-sig")))}
    stars = catalog()
    namespace = dict(np=np, proj_plane_pixel_scales=proj_plane_pixel_scales, need=need)
    width = pinned("BKL046-ZTF-M20-PS1-PSF-20261207/misura.py")
    funcs = [n for n in ast.walk(ast.parse(width)) if isinstance(n,ast.FunctionDef) and n.name in ("shape","aperture_fraction")]
    need(len(funcs) == 2, "WIDTH_CODE")
    exec(compile(ast.Module(body=funcs,type_ignores=[]), "pinned_psf", "exec"), namespace)
    align = load_code("BKL046-ZTF-Flat-Substitution-20261207/misura.py")["offset_from_wcs"]
    diagnostics = []
    sample = load_code("BKL046-M20-Copertura-Sei-Visite-20261207/verifica.py")["sampler"](ROOT,diagnostics)
    with np.load(BytesIO(pinned("BKL046-M8-Pesi-Pixel-20261207/campioni.npz"))) as f:
        sky = SkyCoord(f["ra"], f["dec"], unit="deg")
        common = np.logical_and.reduce([np.isfinite(f[b+"_flux"]) & (f[b+"_quality"] >= 90) for b in ("ha","r","i")])
    for name, digest in RAW_PINS.items():
        need(sha256((raw_dir / name).read_bytes()).hexdigest() == digest, "RAW_PIN:" + name)
    refs = {name.split("-")[0] for name in RAW_PINS}
    complete = sorted(ref for ref in refs if all((raw_dir / f"{ref}-{kind}.fits").is_file() for kind in ("sciimg","mskimg")))
    slots = {field: shassa_slots(field, sky) for field in ("119","153")}
    by_night, records = {}, []
    for ref in complete:
        record, accepted = measure_pair(raw_dir, ref, meta[ref], stars, sky, sample, align, namespace["shape"])
        records.append(record)
        if accepted is not None:
            date = ref[:8]
            by_night[date] = by_night.get(date, np.zeros(sky.shape,dtype=bool)) | accepted

    def coverage(array):
        index = np.flatnonzero(array.sum(axis=1) >= 20)
        return {"cells": len(index), "samples": int(array[index].sum()),
                "shassaPixels": {key: len({field[i] for i in index if i in field}) for key,field in slots.items()}}

    counts = {year: sum((value.astype(int) for date,value in by_night.items() if date.startswith(year)), np.zeros(sky.shape,dtype=int))
              for year in ("2018","2019")}
    evidence = {"gaiaCandidates": len(stars), "pairs": records, "unpairedReferences": sorted(refs - set(complete)),
                "qualifiedDistinctNights": {y: sorted(d for d in by_night if d.startswith(y)) for y in counts},
                "coverage": {"pairedVphas": coverage(common),
                             **{year: {str(n): coverage(common & (count >= n)) for n in (1,2)} for year,count in counts.items()},
                             "twoEpochs": {str(n): coverage(common & (counts["2018"] >= n) & (counts["2019"] >= n)) for n in (1,2)}},
                "targetFwhmArcsec": 4, "vphasQualityMinimumAllThreeBands": 90, "minimumPairedFineSamplesPerCell": 20,
                "pins": PINS, "scientificClosure": False, "nativePixInsightAdmissionRequested": False}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(evidence, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
