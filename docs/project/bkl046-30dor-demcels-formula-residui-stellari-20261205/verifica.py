"""Apply the published DeMCELS continuum equation to frozen stellar positions."""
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


def manifest(path, digest):
    return json.loads(pinned(path, digest))


def load_products(entries):
    data = {}
    coords = {}
    for mode, directory, entry in entries:
        name = entry.get("name") or entry["file"]
        raw = pinned(directory / name, entry["sha256"])
        if "bytes" in entry and len(raw) != entry["bytes"]:
            raise ValueError(f"{name}: product size differs")
        with fits.HDUList.fromstring(raw) as image:
            data[mode] = np.asarray(image[0].data, dtype=np.float64)
            coords[mode] = WCS(image[0].header).celestial
    if len({v.shape for v in data.values()}) != 1:
        raise ValueError("Product shapes differ")
    return data, coords


def overview(rows):
    methods = ("simple", "sii60", "sii400")
    return {
        method: {
            "signAgreement": sum(bool(np.sign(r[method]) == np.sign(r["line"])) for r in rows),
            "medianAbsoluteErrorDn": statistics.median(abs(r[method]-r["line"]) for r in rows),
            "meanAbsoluteErrorDn": statistics.mean(abs(r[method]-r["line"]) for r in rows),
        }
        for method in methods
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    base = args.archive
    raw = base / "BKL046-30Dor-DeMCELS-continuuum-20261203"
    line = base / "BKL046-30Dor-DeMCELS-candidato-fondo-20261203"
    sii = base / "BKL046-30Dor-DeMCELS-formula-continuo-20261203"
    signed = base / "BKL046-30Dor-residui-stellari-firmati-20261204"
    catalog = base / "BKL046-30Dor-PSF-stelle-comuni-20261203"
    pins = dict(
        raw="12c3dc64597fdc6fde23bea332d0d42268f0b60b2e8324bb3598587024c05ef4",
        line="fb04e426019110df544880096925a03164d139aaf2628c90126389aa6838059b",
        sii="64a850d09288c59f6b28e49d694583b07ac53866df92a784692fd065720098a5",
        signed="cf97b7e9f6e7719d5656309fb202601bf4930b2b9c5e57565df2425c52f8ec25",
        catalog="245f7231f9cc66ae215161946178a7abe8d4cdec6280dd1c8ed9e49fe5cf9055",
        fitter="36e13e46e69073ea1d4e419bee03bbcd7c451d694b16f7beb2b70fb99fe610b3",
    )
    methods = [n for n in ast.parse(pinned(signed/"verifica.py", pins["fitter"])).body
               if isinstance(n, ast.FunctionDef) and n.name == "amplitude"]
    if len(methods) != 1:
        raise ValueError("Missing stellar amplitude method")
    scope = {}
    exec(compile(ast.Module(body=methods,type_ignores=[]), "<frozen-amplitude>", "exec"), scope)
    amplitude = scope["amplitude"]
    stars = {r["gaiaId"]: r for r in manifest(catalog/"riscontro.json", pins["catalog"])["candidates"]}
    signed_rows = manifest(signed/"riscontro.json", pins["signed"])["rows"]
    raw_manifest = manifest(raw/"ingressi.json", pins["raw"])["assets"]
    line_manifest = manifest(line/"ingressi.json", pins["line"])["assets"]
    sii_manifest = manifest(sii/"sii-acquisizione.json", pins["sii"])
    results = {}
    for tile in sorted({r["tile"] for r in signed_rows}):
        rows = [r for r in signed_rows if r["tile"] == tile]
        targets = [stars[r["gaiaId"]] for r in rows]
        sky = SkyCoord([s["ra"] for s in targets], [s["dec"] for s in targets], unit="deg")
        entries = [(r["product"],raw,r) for r in raw_manifest if r["tile"] == tile]
        entries += [("line",line,r) for r in line_manifest if r["tile"] == tile]
        entries += [(r["mode"],sii,r) for r in sii_manifest if r["tile"] == tile]
        data, wcs = load_products(entries)
        modes = {"N662","r","line","N673.t060","N673.t400"}
        if set(data) != modes or len(entries) != len(modes):
            raise ValueError("Unexpected band inventory")
        x, y = wcs["line"].world_to_pixel(sky)
        for key in sorted(modes-{"line"}):
            bx, by = wcs[key].world_to_pixel(sky)
            if np.max(np.hypot(x-bx, y-by)) >= 0.001:
                raise ValueError("Band mismatch on stellar pixel grid")
        scale = float(np.sqrt(np.prod(proj_plane_pixel_scales(wcs["line"])))) * 3600
        valid = np.logical_and.reduce([np.isfinite(data[key]) for key in sorted(modes)])
        ha, red = data["N662"], data["r"]
        choices = {
            "line": data["line"], "simple": ha-red,
            "sii60": ha-(1480*red-160*ha-100*data["N673.t060"])/1220,
            "sii400": ha-(1480*red-160*ha-100*data["N673.t400"])/1220,
        }
        variants = {name: np.where(valid, arr, np.nan) for name, arr in choices.items()}
        measured = []
        for i, row in enumerate(rows):
            point = (x[i],y[i])
            width = row["n662FwhmArcsec"]
            values = {k: amplitude(a,point,scale,width,np) for k,a in variants.items()}
            if any(v is None or not np.isfinite(v) for v in values.values()):
                raise ValueError("A frozen stellar position has insufficient common support")
            if abs(values["line"]-row["signedAmplitudeDn"]) > 1e-8:
                raise ValueError("Common-support line-map amplitude differs from prior fit")
            measured.append({"gaiaId": row["gaiaId"], **values})
        results[tile] = {"measurements": len(measured), "comparisons": overview(measured), "rows": measured}
    report = {
        "schema": "BKL046_30DOR_DEMCELS_CONTINUUM_FORMULA_STELLAR_RESIDUALS_V1",
        "sourceSha256": pins, "commonSupport": True, "tiles": results,
        "usedPublishedBandWidthsAngstrom": {"r":1480,"N662":160,"N673":100},
        "lineProductPsfQualified": False, "scientificClosuresAdded": 0,
    }
    payload = json.dumps(report, indent=2, allow_nan=False) + "\n"
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        out.write(payload)


if __name__ == "__main__":
    main()
