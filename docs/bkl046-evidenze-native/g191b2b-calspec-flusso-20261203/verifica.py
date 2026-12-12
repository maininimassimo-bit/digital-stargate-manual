"""Reconcile ACS F606W saturated photometry with the archived CALSPEC band mean."""
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import zipfile


PINS = {
    "archive": "9ceacc6767182382a5300484ff527d5ab554480c92b52080716acad0169a60d5",
    "measurements": "a97516044bcf18c665ef0feb5c4d2fb8845957bd8585dd794143f289520852da",
    "response": "03711db8880801b8bbf5b5a7ff91fa6aedab503558d49cde9cffac8bd702fe66",
    "g191b2b_mod_012.fits": "46dae597af178928b193af97d91a3e903696bc4466092c6d5720dcd3fbedcf4a",
    "g191b2b_stiswfcnic_004.fits": "427fe3d863dc01de9724cbc777b8050c20951c07a3a94e0d3fcbac44d867d28c",
}
EE = 0.946


def check(raw, role):
    if sha256(raw).hexdigest() != PINS[role]:
        raise ValueError(f"Unverified {role}")
    return raw


def model_means(archive_path):
    import numpy as np
    from astropy.io import fits
    from astropy.io.votable import parse_single_table

    with zipfile.ZipFile(io.BytesIO(check(archive_path.read_bytes(), "archive"))) as archive:
        if len(archive.namelist()) != len(set(archive.namelist())):
            raise ValueError("Duplicated archive members")
        previous = json.loads(archive.read("riscontro-1.json"))["bandMeans"]
        response = parse_single_table(io.BytesIO(check(archive.read("F606W.vot"), "response"))).to_table()
        x = np.asarray(response["Wavelength"], dtype=float)
        transmission = np.asarray(response["Transmission"], dtype=float)
        if not (np.all(np.diff(x) > 0) and np.all(transmission >= 0)):
            raise ValueError("Invalid F606W response")
        means = {}
        for name in ("g191b2b_mod_012.fits", "g191b2b_stiswfcnic_004.fits"):
            archive_bytes = check(archive.read(name), name)
            with fits.open(io.BytesIO(archive_bytes), memmap=False) as stack:
                table = stack[1]
                lam = np.asarray(table.data["WAVELENGTH"], dtype=float)
                flux = np.asarray(table.data["FLUX"], dtype=float)
                if (table.columns["WAVELENGTH"].unit.lower() not in ("angstrom", "angstroms")
                        or table.columns["FLUX"].unit.lower() != "flam"):
                    raise ValueError("Unexpected CALSPEC units")
            if not (np.all(np.diff(lam) > 0) and lam[0] <= x[0] <= x[-1] <= lam[-1]):
                raise ValueError("Incomplete spectral support")
            grid = np.union1d(x, lam[(lam >= x[0]) & (lam <= x[-1])])
            spectrum = np.interp(grid, lam, flux)
            w = np.interp(grid, x, transmission) * grid
            result = float(np.trapezoid(spectrum*w, grid) / np.trapezoid(w, grid))
            if result <= 0 or abs(result/previous[name]["F606W"]["meanFlam"]-1) > 1e-14:
                raise ValueError("Archived CALSPEC mean did not reproduce")
            means[name] = result
    return means


def comparison(rate, photflam, means):
    value = rate * photflam / EE
    return {
        "electronRateInAperture": rate,
        "meanFlam": value,
        "differencePercent": {name: 100*(value/expected-1) for name, expected in means.items()},
    }


def main(packages, archive, ledger, out):
    sys.path.insert(0, str(packages))
    import astropy
    import numpy as np
    if (np.__version__, astropy.__version__) != ("2.3.5", "7.2.0"):
        raise ValueError("Dependency versions")
    means = model_means(archive)
    prior = json.loads(check(ledger.read_bytes(), "measurements"))
    if len(prior["results"]) != 5:
        raise ValueError("Unexpected exposures")
    output = {"shortReference": [], "saturatedExposures": []}
    for row in prior["results"]:
        primary = row["program"] == 9661
        if row["state"] != "COMPARED" or row["gain"] != (4 if primary else 2) or row["fullwell"] < 1:
            raise ValueError("Unexpected exposure state")
        block = {"root": row["exposure"], "program": row["program"], "gain": row["gain"],
                 "photflam": row["photflam"], "settings": []}
        for sky in ([35, 48], [42, 55]):
            terms = {item["mode"]: item for item in row["settings"] if item["radius"] == 20 and item["sky"] == sky}
            kept, removed = terms["sharedRetained"], terms["longOnlyExcluded"]
            if kept["shortRate"] != removed["shortRate"]:
                raise ValueError("Short-reference rate changed with the long-only mask")
            if primary:
                output["shortReference"].append({"skyPixels": sky,
                    **comparison(kept["shortRate"], prior["shortPhotflam"], means)})
            block["settings"].append({"skyPixels": sky,
                "retainRecordedFullWell": comparison(kept["longRate"], row["photflam"], means),
                "excludeFullWellOnlyInLong": comparison(removed["longRate"], row["photflam"], means)})
        output["saturatedExposures"].append(block)
    if len(output["shortReference"]) != 2:
        raise ValueError("Unexpected short-reference support")
    result = {
        "schema": "BKL046_G191B2B_ACS_F606W_CALSPEC_ABSOLUTE_SCALE_V1",
        "pins": PINS,
        "archiveMeanReproduced": True,
        "radiusPixels": 20,
        "encircledEnergy": EE,
        "calspecPhotonWeightedMeanFlam": means,
        "photometricUnits": "erg cm^-2 s^-1 Angstrom^-1",
        "measurements": output,
        "referenceIndependentOfACSCalibration": False,
        "independentAbsoluteFluxQualified": False,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(item) for item in sys.argv[1:]))
