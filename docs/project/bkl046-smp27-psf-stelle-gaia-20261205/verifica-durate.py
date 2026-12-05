"""Compare the same matched stellar cores in the T16 30 s and 800 s stacks."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_area
import numpy as np

from verifica import fit_core


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def fixed(path, expected):
    if digest(path) != expected:
        raise ValueError(f"{path.name}: differs from pinned input")


def main():
    directory, images, destination = map(Path, sys.argv[1:])
    fixed(directory / "verifica.py", "4568c20b19778cda3c767737a48eee30347e97f4c7e0d93f95a055a479d41257")
    reference = directory / "riscontro.json"
    fixed(reference, "21986d5b45a5851aee19bcd6c0e3a0b91f992e06bf2b053375025d6bd5bdf84f")
    pre = read(reference)
    selection = {row["gaiaId"] for row in pre["pairedBothWindows"]}
    base_plan = directory / "piano.json"
    fixed(base_plan, pre["planSha256"])
    rules = read(base_plan)["fit"]
    plan = directory / "piano-durate.json"
    saturation_fraction = read(plan)["maxHeaderSaturationFraction"]
    catalog = directory / "gaia-dr3-smp27-noirlab-queryclient.csv"
    fixed(catalog, pre["catalogSha256"])
    with catalog.open(newline="", encoding="utf-8-sig") as file:
        coordinates = {r["source_id"]: SkyCoord(float(r["ra"]), float(r["dec"]), unit="deg")
                       for r in csv.DictReader(file) if r["source_id"] in selection}

    acq = read(directory / "acquisizione-demcels.json")["targets"][0]["matchedTiles"]["LMC_c35_T16"]
    inputs, frames = {}, {}
    for kind, seconds in (("N662.t030", 30), ("N662.t800", 800)):
        pin, = [v for v in acq if v["kind"] == kind]
        path = images / pin["file"]
        fixed(path, pin["sha256"])
        with fits.open(path) as hdus:
            hdr = hdus[0].header
            if (hdr["OBJECT"] != "LMC_c35_T16" or hdr["EXPTIME"] != seconds
                    or not hdr["FILTER"].startswith("N662 ")):
                raise ValueError("Unexpected product metadata")
            wcs = WCS(hdr).celestial
            frames[seconds] = (hdus[0].data.astype(float), wcs, float(hdr["SATURATE"]),
                               float(np.sqrt(proj_plane_pixel_area(wcs)) * 3600))
            inputs[str(seconds)] = {**pin, "ccdInputLines": hdr["N_EXP"], "combination": hdr["COMBINET"],
                                    "resampling": hdr["RESAMPT1"], "kred": hdr["COMMIT"]}
    results = []
    for sid, coord in sorted(coordinates.items()):
        fits_by_time = {}
        for seconds, (data, wcs, saturated, scale) in frames.items():
            x, y = map(float, wcs.world_to_pixel(coord))
            ix, iy = round(x), round(y)
            fits_by_time[str(seconds)] = {}
            for half in rules["halfSizesPixels"]:
                result = fit_core(data, x, y, half, scale, rules)
                if result["result"] == "MEASURED":
                    stamp = data[iy-half:iy+half+1, ix-half:ix+half+1]
                    fraction = float(stamp.max()/saturated)
                    result["stampMaximumFractionOfStackHeaderSaturation"] = fraction
                    if fraction >= saturation_fraction:
                        result["result"] = "STACK_PEAK_TOO_CLOSE_TO_SATURATION"
                fits_by_time[str(seconds)][str(half)] = result
        delta = {}
        for half, a in fits_by_time["30"].items():
            b = fits_by_time["800"][half]
            if a["result"] == b["result"] == "MEASURED":
                delta[half] = b["widthCircularizedArcsec"] - a["widthCircularizedArcsec"]
        results.append({"gaiaId": sid, "fits": fits_by_time, "delta800Minus30Arcsec": delta})
    report = {"schema": "BKL046_SMP27_PSF_DISJOINT_EXPOSURE_DURATION_V1",
              "pinnedPlanSha256": digest(plan), "sourcePsfSha256": digest(reference),
              "inputs": inputs, "results": results, "rawExposureIdentitiesVerified": False,
              "causalEffectOfDurationEstablished": False, "scientificClosure": False}
    with destination.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
