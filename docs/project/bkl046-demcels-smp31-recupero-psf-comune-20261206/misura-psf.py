"""Measure the stellar covariance on the actual short exposures for SMP31."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

from astropy.coordinates import SkyCoord
import numpy as np

INPUTS = {
    "detectors": "532194c15c22f6fb48262a9f007b8957b798ec124f6f72f791a784d4d07c6bbd",
    "photometry": "28c58bcd1e0bd9e07a1f4de9ed6fec28651d89bee9fe7a4c3ad7c915e07d7135",
    "prepare": "5784037834a7fc4d08176d0a069cfe2aa2fde1db09f61f43cc6b9a42ab7ecb6a",
    "stellar": "bc39fce232626a7355280a559153f7f62620de3816b93e0cffa470f3fd199282",
    "gaiaManifest": "b722e14806faf6282ffe1a4a6b764ac1e43f2016be0c71c193befe1436f4b0c9",
}


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"{path.name}: fingerprint differs")
    return data


def main(det, phot, gaia, phot_code, stars_code, output):
    exposures = json.loads(checked(det / "riscontro.json", INPUTS["detectors"]))["observations"]
    photometry = json.loads(checked(phot / "riscontro.json", INPUTS["photometry"]))
    fields = json.loads(checked(gaia / "acquisizione-completa.json", INPUTS["gaiaManifest"]))["fields"]
    checked(phot_code, INPUTS["prepare"])
    checked(stars_code, INPUTS["stellar"])
    photo = runpy.run_path(str(phot_code))
    model = runpy.run_path(str(stars_code))
    field, = [item for item in fields if item["target"] == "LMC-SMP-31"]
    source = SkyCoord(*field["positionDegrees"], unit="deg")
    cat = field["catalog"]
    cat_raw = checked(gaia / cat["name"], cat["sha256"])
    _, sample = model["select"](cat_raw, source)
    slots = {name: point for name, _, point in sample}
    training = set(photometry["trainingGaiaIds"])
    held = set(photometry["holdoutGaiaIds"])
    assert training.isdisjoint(held) and (training | held) <= slots.keys()
    entries = []
    for row in exposures:
        if row["exposureSeconds"] != 30:
            continue
        pix, dq, wcs, _ = photo["prepare"](det, row)
        clean = np.where(dq == 0, pix, np.nan)
        groups = {}
        for role, ids in (("training", training), ("holdout", held)):
            results = []
            for name in sorted(ids):
                try:
                    shape = model["width"](clean, wcs, slots[name], 0)
                    results.append({"gaia": name, "covarianceSkyArcsec2": shape["covarianceSkyArcsec2"]})
                except ValueError as exc:
                    results.append({"gaia": name, "failure": str(exc)})
            groups[role] = results
        valid = [item["covarianceSkyArcsec2"] for item in groups["training"] if "covarianceSkyArcsec2" in item]
        groups["trainingPairsUsed"] = len(valid)
        if len(valid) >= 3:
            groups["medianStellarCovarianceSkyArcsec2"] = np.median(valid, axis=0).tolist()
        else:
            groups["failure"] = "Fewer than three training stars meet the DQ and fit criteria"
        entries.append({"observation": row["observation"], **groups})
    assert len(entries) == 6
    usable = [np.asarray(row["medianStellarCovarianceSkyArcsec2"]) for row in entries
              if "medianStellarCovarianceSkyArcsec2" in row]
    maxima = [float(np.linalg.eigvalsh(matrix)[-1]) for matrix in usable]
    common = 1.10 * max(maxima) if len(usable) >= 2 else None
    data = {
        "schema": "BKL046_SMP31_SHORT_REAL_STELLAR_COVARIANCE_V1",
        "inputs": INPUTS, "gaiaCatalogSha256": cat["sha256"],
        "commonCircularSigmaSquaredSkyArcsec2": common,
        "stellarCovarianceTrainingOnly": True, "entries": entries,
        "physicalPsfGloballyQualified": False, "scientificClosure": False,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(data, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
