import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


def pinned(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Different input {path.name}")
    return value


def main():
    directory, runtime, support, archive = map(Path, sys.argv[1:])
    sys.path[:0] = [str(runtime), str(support)]
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy import units as u
    from astropy.wcs import WCS
    from astropy.wcs.utils import proj_plane_pixel_scales
    from scipy.optimize import least_squares

    earlier = archive / "BKL046-30Dor-PSF-stelle-comuni-20261203" / "verifica.py"
    source = pinned(earlier, "c1b4613f59326d85d09e8e26d272cb4eea7814573b17a0db4cecd6605ef2593d")
    functions = [node for node in ast.parse(source).body
                 if isinstance(node, ast.FunctionDef) and node.name == "fit_core"]
    if len(functions) != 1:
        raise ValueError("Frozen fit function absent")
    scope = {"np": np, "least_squares": least_squares}
    exec(compile(ast.Module(body=functions, type_ignores=[]), str(earlier), "exec"), scope)
    fit_core = scope["fit_core"]

    raw = archive / "BKL046-N11-DeMCELS-trasferimento-20261203"
    narrow = archive / "BKL046-N11-DeMCELS-formula-continuo-20261203"
    gaia = json.loads(pinned(raw / "gaia.json", "65572322909103b63d28d3cfd90e1af1760112a7ef29be948d3b4e3f4f651ea7"))
    images = json.loads(pinned(raw / "acquisizione.json", "3961adb4f36fed41bcee6328b2e2eaafa1c44d5ba02f460bad2393cef19c0531"))
    sii = json.loads(pinned(narrow / "sii-acquisizione.json", "dad3ede5a795e791a72a43d9a79f65f9c61410d834f332249353a38a5502263c"))
    if (len(gaia), len(images), len(sii)) != (4, 24, 12):
        raise ValueError("Unexpected N11 asset count")

    records = {}
    coordinates = {}
    selection = {}
    for field, asset in gaia.items():
        stars = json.loads(pinned(raw / asset["file"], asset["sha256"]))["data"]
        if len(stars) != asset["rows"]:
            raise ValueError("Unexpected Gaia census")
        coords = SkyCoord([s["ra"] for s in stars] * u.deg, [s["dec"] for s in stars] * u.deg)
        _, distance, _ = coords.match_to_catalog_sky(coords, nthneighbor=2)
        indices = [i for i, star in enumerate(stars) if star["phot_g_mean_mag"] is not None
                   and 16 <= star["phot_g_mean_mag"] <= 19.5 and distance[i].arcsec >= 3]
        selection[field] = dict(catalogued=len(stars), selected=len(indices))
        coordinates[field] = coords[indices]
        records[field] = [dict(gaiaId=str(stars[i]["source_id"]), g=stars[i]["phot_g_mean_mag"],
                               nearestGaiaArcsec=float(distance[i].arcsec), products={}) for i in indices]

    assets = [(raw / row["filename"], row, row["kind"]) for row in images]
    assets += [(narrow / row["file"], row, row["exposure"]) for row in sii]
    modes = sorted({m for _, _, m in assets})
    for path, asset, mode in assets:
        pinned(path, asset["sha256"])
        field, tile = (asset[key] for key in ("field", "tile"))
        with fits.open(path, memmap=True) as hdus:
            image = hdus[0]
            wcs = WCS(image.header).celestial
            scales = proj_plane_pixel_scales(wcs) * 3600
            if max(scales) / min(scales) >= 1.12:
                raise ValueError("Pixel anisotropy violates fit assumptions")
            scale = float(np.sqrt(np.prod(scales)))
            x, y = wcs.world_to_pixel(coordinates[field])
            neg = -image.data if mode == "ha_sub_r" else None
            for record, px, py in zip(records[field], x, y, strict=True):
                fits_by_tile = record["products"].setdefault(tile, {})
                if mode in fits_by_tile:
                    raise ValueError("Duplicate input product")
                value = fit_core(image.data, None, px, py, scale, False) if np.isfinite(px+py) else {"state": "OUTSIDE"}
                fits_by_tile[mode] = value
                if neg is not None:
                    fits_by_tile["negativeResidual"] = (fit_core(neg, None, px, py, scale, False)
                                                        if np.isfinite(px+py) else {"state": "OUTSIDE"})

    all_samples = [(field, record["gaiaId"], tile, fit)
                   for field, group in records.items() for record in group
                   for tile, fit in record["products"].items()]
    if any(set(fit) != {*modes, "negativeResidual"} for _, _, _, fit in all_samples):
        raise ValueError("Product cohort differs")
    state_counts = {mode: dict(Counter(fit[mode]["state"] for _, _, _, fit in all_samples))
                    for mode in (*modes, "negativeResidual")}
    paired = [dict(field=field, gaiaId=star, tile=tile, fwhmArcsec={
                mode: fit[mode]["fwhmArcsec"] for mode in modes if fit[mode]["state"] == "MEASURED"})
              for field, star, tile, fit in all_samples if fit["N662.t030"]["state"] == "MEASURED"]
    matches = {mode: [row["fwhmArcsec"][mode] - row["fwhmArcsec"]["N662.t030"]
                      for row in paired if mode in row["fwhmArcsec"]] for mode in modes if mode != "N662.t030"}
    report = dict(schema="BKL046_N11_DEMCELS_COMMON_GAIA_CORE_V1", selection=selection,
                  candidates=records, stateCounts=state_counts, bandPairs=paired,
                  pairedWidthDifferenceArcsec=matches, nativeExecutions=0,
                  commonKernelQualified=False, gaiaEpochPropagated=False)
    with (directory / "riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps({"selection": selection, "states": state_counts, "paired": paired, "delta": matches}))


if __name__ == "__main__":
    main()

