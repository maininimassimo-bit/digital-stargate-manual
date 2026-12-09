"""Freeze the three Orion inputs and native process settings for review."""

from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
MANIFEST_SHA = "052d7a2a54a21192ad39914932580b22ee7863e4544b58707e3ee12a4fee548f"
PLAN_SHA = "51a346d4322520a77f3a1b817d71077914f68610396d025af1c7590fc68a6b34"
MARS_SHA = "ac1e1ef999c63e82aa8c2b1630f229e61deb3d704fcd48cff06ad3f828620f19"
ARMS = ("original", "gradientOnly", "gradientAndSources")
CODE = {
    "BKL046-MARS-DECam-Produttore-Differenziale-20261209/produttore.js":
        "57fd0a1f23d326f3a91b22b6be7c65781a5807f0d5c29325d7e611960ed54e5d",
    "BKL046-MARS-DECam-Callback-Differenziale-20261209/verifica_prodotto.py":
        "37c5f6cde05704bc48529d7bab1c61e1bc8e95b47acc43d06d695f61a5406c8f",
    "BKL046-MARS-DECam-Trasporto-Differenziale-20261209/trasporto.py":
        "a51ab7aeedf302441287a4fbee2b74aeaebd8c824fd70d2de6193bb46ac825af",
    "BKL046-MARS-MGC-Scala-Comune-20261209/verifica.cjs":
        "0bd02ad3927a67b5158a21a91e583b4bc0e04135a3a29017862cb200216585ad",
}


def pinned(file, expected):
    data = file.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pinned input differs: {file.name}")
    return data


def freeze(asset_directory, mars_path, output):
    from astropy.io import fits
    from astropy.wcs import WCS
    import numpy as np

    manifest = json.loads(pinned(asset_directory / "manifest.json", MANIFEST_SHA))
    plan = json.loads(pinned(asset_directory / "piano-candidato.json", PLAN_SHA))
    for name, digest in CODE.items():
        pinned(ROOT.parent / name, digest)
    if (mars_path.name != Path(plan["mars"]["path"]).name or plan["mars"]["sha256"] != MARS_SHA
            or mars_path.stat().st_size != plan["mars"]["byteLength"]):
        raise ValueError("MARS database identity")
    with mars_path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != MARS_SHA:
            raise ValueError("MARS database digest")
    if plan["fieldOrder"] != ["Orion", "M20"] or plan["reviewed"] or plan["admissionRequested"]:
        raise ValueError("Unexpected baseline status")
    settings = plan["referenceModel"]
    expected_settings = {"command": "model", "grayMARSFilter": "R", "gradientScalePixels": 1024,
                         "autoScaleFactors": False, "enforceFieldLimits": True, "allowMARSMosaics": False,
                         "edgeCorrection": False}
    if settings != expected_settings:
        raise ValueError("Frozen MGC settings differ")
    baseline = plan["fields"]["Orion"]
    historical_coords = [(x, y) for x, y, _ in baseline["samples"]]
    probe_coords = [(row["x"], row["y"]) for row in manifest["probes"]]
    coords = historical_coords[:3] + probe_coords
    if len(set(coords)) != 5:
        raise ValueError("Planning sentinels must cover distinct pixels")
    width, height = manifest["geometry"]
    grid_x, grid_y = np.meshgrid(np.linspace(0, width-1, 33), np.linspace(0, height-1, 33))
    immutable_keys = ("CCDNUM", "DETPOS", "FILTER", "EXPTIME", "DATE-OBS", "TIMESYS", "MJD-OBS")
    baseline_wcs = None
    stages = {}
    for sequence, arm in enumerate(ARMS, 1):
        entry = manifest["original"] if sequence == 1 else manifest["variants"][arm]
        name, digest = entry["name"], entry["sha256"]
        if Path(name).name != name or not name.endswith(".fits"):
            raise ValueError("Unexpected FITS name")
        raw = pinned(asset_directory / name, digest)
        if len(raw) != entry["bytes"]:
            raise ValueError("Unexpected FITS length")
        with fits.open(BytesIO(raw), memmap=False) as stack:
            image = stack[0]
            if (len(stack) != 1 or image.header["BITPIX"] != -32 or image.data.shape != (height, width)
                    or image.verify_checksum() != 1 or image.verify_datasum() != 1
                    or not np.isfinite(image.data).all()):
                raise ValueError("FITS geometry, checksum or sample domain")
            sentinels = [[x, y, float(image.data[y, x])] for x, y in coords]
            metadata = tuple(image.header[key] for key in immutable_keys)
            wcs = WCS(image.header).celestial
            if not wcs.has_celestial:
                raise ValueError("FITS celestial WCS missing")
            grid = wcs.pixel_to_world(grid_x, grid_y)
            if sequence == 1:
                historical = [[x, y, float(image.data[y, x])] for x, y in historical_coords]
                if historical != baseline["samples"] or digest != baseline["fits"]["sha256"]:
                    raise ValueError("Baseline sentinels differ")
                baseline_wcs, baseline_metadata = grid, metadata
            separation = baseline_wcs.separation(grid).arcsec
            if metadata != baseline_metadata or not np.isfinite(separation).all() or separation.max() > 1e-8:
                raise ValueError("FITS metadata or WCS mismatch")
        calibrated = f"stage-{sequence}-calibrated.xisf"
        stages[arm] = {
            "sequence": sequence,
            "spfc": {"arm": arm, "field": "Orion", "inputFits": name, "inputFitsSha256": digest,
                     "samples": sentinels, "outputXisf": calibrated,
                     "grayFilterName": baseline["grayFilterName"], "deviceQECurveName": baseline["deviceQECurveName"]},
            "mgc": {"inputXisf": calibrated, "outputXisf": f"stage-{sequence}-model.xisf",
                    "databaseTable": [[True, mars_path.name]], "step": settings},
            "fitsBytes": len(raw), "wcsMaximumOffsetArcsec": float(separation.max()),
        }
    definition = {"schema": "BKL046_DECAM_ORION_DIFFERENTIAL_PLAN_DRAFT_V1", "armOrder": ARMS, "stages": stages,
                  "sourceManifestSha256": MANIFEST_SHA, "referencePlanSha256": PLAN_SHA,
                  "codeSha256": CODE, "mars": {"leaf": mars_path.name, "sha256": MARS_SHA,
                                              "bytes": plan["mars"]["byteLength"]},
                  "gaiaLeaves": [Path(name).name for name in plan["gaiaPaths"]],
                  "configuredGaiaSha256": plan["configuredGaiaSha256"],
                  "settingsSha256": plan["settingsSha256"], "isolatedSlot": plan["isolatedSlot"],
                  "wcsGridPoints": int(grid_x.size), "geometry": [width, height],
                  "reviewed": False, "admissionRequested": False, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(definition, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    assets, mars, packages, output = map(Path, sys.argv[1:])
    sys.path.insert(0, str(packages.resolve(strict=True)))
    freeze(assets, mars, output)
