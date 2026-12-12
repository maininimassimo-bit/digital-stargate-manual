"""Measure signed line-map residuals relative to matched N662 stellar cores."""
import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import statistics

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"{path.name}: source digest differs")
    return raw


def json_pin(path, digest):
    return json.loads(pinned(path, digest))


def image(root, member):
    name = member.get("filename") or member["name"]
    data = pinned(root / name, member["sha256"])
    if len(data) != member["bytes"]:
        raise ValueError(f"{name}: product size differs")
    return fits.HDUList.fromstring(data)


def measure(narrow_image, line_header, coords, width, fit):
    header = narrow_image.header
    for card in ("EXPTIME", "GAIN", "FILTER", "N_EXP"):
        if header[card] != line_header[card]:
            raise ValueError(f"Unmatched line and N662 product {card}")
    if any(k in header or k in line_header for k in ("BUNIT", "PHOTFLAM", "MAGZP", "MAGZERO")):
        raise ValueError("Unexpected calibration cards require explicit interpretation")
    wcs = WCS(header).celestial
    scale = float(np.sqrt(np.prod(proj_plane_pixel_scales(wcs)))) * 3600
    point = wcs.world_to_pixel(coords)
    numerator_pixel = WCS(line_header).celestial.world_to_pixel(coords)
    delta = float(np.linalg.norm(np.asarray(point) - numerator_pixel))
    if delta > 0.001:
        raise ValueError("N662 and line-map local pixel grids differ")
    denominator = fit(narrow_image.data, point, scale, width, np)
    if denominator is None or not np.isfinite(denominator) or denominator <= 0:
        raise ValueError("Matched N662 core must have positive measurable amplitude")
    return denominator, delta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    base = args.archive
    dor = base / "BKL046-30Dor-residui-stellari-firmati-20261204"
    raw = base / "BKL046-30Dor-DeMCELS-continuuum-20261203"
    sub = base / "BKL046-30Dor-DeMCELS-candidato-fondo-20261203"
    n11 = base / "BKL046-N11-DeMCELS-trasferimento-20261203"
    sources = {
        "dorSigned": "cf97b7e9f6e7719d5656309fb202601bf4930b2b9c5e57565df2425c52f8ec25",
        "dorCatalog": "245f7231f9cc66ae215161946178a7abe8d4cdec6280dd1c8ed9e49fe5cf9055",
        "dorNarrow": "12c3dc64597fdc6fde23bea332d0d42268f0b60b2e8324bb3598587024c05ef4",
        "dorLine": "fb04e426019110df544880096925a03164d139aaf2628c90126389aa6838059b",
        "n11Signed": "0059f47fdfcebcdec63cf5df1227c5cece47a047759d5a498ffb833ed967133a",
        "n11Catalog": "65572322909103b63d28d3cfd90e1af1760112a7ef29be948d3b4e3f4f651ea7",
        "n11Images": "3961adb4f36fed41bcee6328b2e2eaafa1c44d5ba02f460bad2393cef19c0531",
        "amplitudeModel": "36e13e46e69073ea1d4e419bee03bbcd7c451d694b16f7beb2b70fb99fe610b3",
    }
    source = pinned(dor / "verifica.py", sources["amplitudeModel"])
    methods = [n for n in ast.parse(source).body
               if isinstance(n, ast.FunctionDef) and n.name == "amplitude"]
    if len(methods) != 1:
        raise ValueError("Missing frozen stellar amplitude fit")
    scope = {}
    exec(compile(ast.Module(body=methods,type_ignores=[]), "<frozen-amplitude>", "exec"), scope)
    fit = scope["amplitude"]
    dor_input = json_pin(dor / "riscontro.json", sources["dorSigned"])["rows"]
    dor_catalog = {r["gaiaId"]: r for r in json_pin(
        base / "BKL046-30Dor-PSF-stelle-comuni-20261203" / "riscontro.json", sources["dorCatalog"])["candidates"]}
    dor_narrow = {r["tile"]: r for r in json_pin(raw / "ingressi.json", sources["dorNarrow"])["assets"]
                  if r["product"] == "N662"}
    dor_line = {r["tile"]: r for r in json_pin(sub / "ingressi.json", sources["dorLine"])["assets"]}
    n11_input = json_pin(base / "BKL046-N11-DeMCELS-residui-gaia-flusso-20261205" /
                         "riscontro.json", sources["n11Signed"])["signedMeasurements"]
    n11_catalog = json_pin(n11 / "gaia.json", sources["n11Catalog"])
    stars = {}
    for region, entry in n11_catalog.items():
        stars[region] = {str(r["source_id"]): r for r in json_pin(n11 / entry["file"], entry["sha256"])["data"]}
    n11_images = {(r["field"], r["tile"], r["kind"]): r for r in
                  json_pin(n11 / "acquisizione.json", sources["n11Images"])}
    result = {}
    for field, rows in (("30 Doradus", dor_input), ("N11", n11_input)):
        scores = []
        for row in rows:
            tile, ident = row["tile"], row["gaiaId"]
            if field == "30 Doradus":
                narrow, line = dor_narrow[tile], dor_line[tile]
                narrow_root, line_root = raw, sub
                star = dor_catalog[ident]
                signed = row["signedAmplitudeDn"]
            else:
                region = row["field"]
                narrow, line = [n11_images[(region,tile,mode)] for mode in ("N662.t030","ha_sub_r")]
                narrow_root = line_root = n11
                star = stars[region][ident]
                signed = row["signedDn"]
                if line["sha256"] != row["imageSha256"]:
                    raise ValueError("N11 numerator was measured on a different file")
            sky = SkyCoord(star["ra"], star["dec"], unit="deg")
            with image(narrow_root, narrow) as hh, image(line_root, line) as ll:
                value, delta = measure(hh[0], ll[0].header, sky, row["n662FwhmArcsec"], fit)
                if hh[0].header["EXPTIME"] != (800 if field == "30 Doradus" else 30):
                    raise ValueError("Unexpected nominal exposure tier")
            scores.append(dict(gaiaId=ident, tile=tile, narrowCoreDn=value, signedResidualDn=signed,
                               residualToNarrowCore=signed/value, gridDeltaPixels=delta,
                               narrowSha256=narrow["sha256"], lineSha256=line["sha256"]))
        ratios = [r["residualToNarrowCore"] for r in scores]
        ratio_by_star = {}
        for row in scores:
            ratio_by_star.setdefault(row["gaiaId"], []).append(row["residualToNarrowCore"])
        result[field] = {
            "nominalN662ExposureSeconds": 800 if field == "30 Doradus" else 30,
            "stellarTileMeasurements": len(scores), "distinctStars": len(ratio_by_star),
            "negativeRatios": sum(x<0 for x in ratios),
            "medianOfStellarMedianRatios": statistics.median(statistics.median(v) for v in ratio_by_star.values()),
            "minimumAndMaximumRatio": [min(ratios), max(ratios)], "rows": scores,
        }
    report = dict(schema="BKL046_DEMCELS_SIGNED_FORCED_RESIDUAL_N662_RATIO_V1",
                  sources=sources, fields=result, physicallyCalibratedAcrossFields=False,
                  independentExposureReuseResolved=False, scientificClosuresAdded=0)
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
