"""Transfer the signed 30 Doradus measurement to the frozen N11 stellar cohort."""
import argparse
import ast
from hashlib import sha256
import itertools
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


def frozen_function(source, name):
    bodies = [node for node in ast.parse(source).body
              if isinstance(node, ast.FunctionDef) and node.name == name]
    if len(bodies) != 1:
        raise ValueError(f"Missing function {name}")
    scope = {"itertools": itertools, "statistics": statistics}
    exec(compile(ast.Module(body=bodies, type_ignores=[]), f"<frozen-{name}>", "exec"), scope)
    return scope[name]


def summarize(model, rows):
    x = [10 ** (-0.4 * (r["gaiaG"] - 18)) for r in rows]
    y = [r["signedDn"] for r in rows]
    _, slope = model(x, y)
    errors = []
    for i, row in enumerate(rows):
        xx, yy = x[:i] + x[i+1:], y[:i] + y[i+1:]
        intercept, held_slope = model(xx, yy)
        errors.append({
            "gaiaId": row["gaiaId"], "fitAbsoluteErrorDn": abs(y[i] - intercept - held_slope*x[i]),
            "constantAbsoluteErrorDn": abs(y[i] - statistics.median(yy)), "trainingSlope": held_slope,
        })
    return {
        "slopeDnPerFluxAtG18": slope, "negativeHeldOutSlopes": sum(r["trainingSlope"] < 0 for r in errors),
        "fluxModelMaeDn": statistics.mean(r["fitAbsoluteErrorDn"] for r in errors),
        "constantModelMaeDn": statistics.mean(r["constantAbsoluteErrorDn"] for r in errors),
        "heldOut": errors,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    base = args.archive
    n11 = base / "BKL046-N11-DeMCELS-trasferimento-20261203"
    scope = base / "BKL046-N11-DeMCELS-PSF-stelle-comuni-20261203"
    amplitude = frozen_function(pinned(
        base / "BKL046-30Dor-residui-stellari-firmati-20261204" / "verifica.py",
        "36e13e46e69073ea1d4e419bee03bbcd7c451d694b16f7beb2b70fb99fe610b3"), "amplitude")
    model = frozen_function(pinned(
        base / "BKL046-30Dor-DeMCELS-residui-gaia-flusso-20261205" / "verifica.py",
        "068fd5cfa509ff0e2cc039bca4d717134f161b9556e80abeaec768b01f8b4ace"), "median_model")
    pairs = json.loads(pinned(scope / "riscontro.json",
                            "e7cf594263f41438804f3b441c500222edd156cbfb219ccb55fa004b2ef7ff4a"))["bandPairs"]
    acquisition = json.loads(pinned(n11 / "acquisizione.json",
                                 "3961adb4f36fed41bcee6328b2e2eaafa1c44d5ba02f460bad2393cef19c0531"))
    gaia = json.loads(pinned(n11 / "gaia.json",
                           "65572322909103b63d28d3cfd90e1af1760112a7ef29be948d3b4e3f4f651ea7"))
    images = {(r["field"], r["tile"]): r for r in acquisition if r["kind"] == "ha_sub_r"}
    stars = {}
    groups = {}
    for pair in pairs:
        field, tile, identity = (pair[k] for k in ("field", "tile", "gaiaId"))
        if field not in stars:
            asset = gaia[field]
            stars[field] = {str(r["source_id"]): r for r in
                            json.loads(pinned(n11 / asset["file"], asset["sha256"]))["data"]}
        star = stars[field][identity]
        asset = images[(field, tile)]
        width = pair["fwhmArcsec"]["N662.t030"]
        raw = pinned(n11 / asset["filename"], asset["sha256"])
        if len(raw) != asset["bytes"]:
            raise ValueError("Invalid image length")
        with fits.HDUList.fromstring(raw) as image:
            wcs = WCS(image[0].header).celestial
            scale = float(np.sqrt(np.prod(proj_plane_pixel_scales(wcs)))) * 3600
            point = wcs.world_to_pixel(SkyCoord(star["ra"], star["dec"], unit="deg"))
            signal = amplitude(image[0].data, point, scale, width, np)
        if signal is None or not np.isfinite(signal):
            raise ValueError(f"Unmeasurable frozen pair {identity}/{tile}")
        group = groups.setdefault(identity, [])
        group.append(dict(gaiaId=identity, field=field, tile=tile, gaiaG=star["phot_g_mean_mag"],
                          signedDn=signal, n662FwhmArcsec=width, imageSha256=asset["sha256"]))
    ordered = [groups[k] for k in sorted(groups)]
    if len(ordered) != 5 or sum(map(len, ordered)) != 8:
        raise ValueError("Unexpected N11 cohort")
    medians = [dict(gaiaId=items[0]["gaiaId"], gaiaG=items[0]["gaiaG"],
                    signedDn=statistics.median(r["signedDn"] for r in items)) for items in ordered]
    choices = [summarize(model, list(rows)) for rows in itertools.product(*ordered)]
    report = {
        "schema": "BKL046_N11_DEMCELS_SIGNED_FORCED_RESIDUAL_GAIA_FLUX_V1",
        "signedMeasurements": [r for items in ordered for r in items],
        "distinctGaiaStars": len(ordered), "stellarMedians": medians,
        "stellarMedianFit": summarize(model, medians),
        "singleTilePerStarChoices": len(choices),
        "negativeSlopeChoices": sum(r["slopeDnPerFluxAtG18"] < 0 for r in choices),
        "lowerHeldOutMaeChoices": sum(r["fluxModelMaeDn"] < r["constantModelMaeDn"] for r in choices),
        "independentExposureReuseResolved": False,
        "physicalFluxOrPsfCalibrated": False, "scientificClosuresAdded": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
