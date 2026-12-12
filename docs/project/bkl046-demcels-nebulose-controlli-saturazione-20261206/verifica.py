"""Compare native saturation flags across three additional DeMCELS–STIS targets."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import time
from urllib.request import urlopen

from astropy.coordinates import SkyCoord

FIELDS = "b722e14806faf6282ffe1a4a6b764ac1e43f2016be0c71c193befe1436f4b0c9"
CATALOG = "eaac6324ba13d0e861fe145b99f534a2a3462382bbc387d08b25a55d367e723a"
MASK = "3c6ce14c57b08e07cbc1b34a4c78cb66b4ac7457b1c15f9339886dc65ed85ccb"
TARGETS = {"LMC-SMP-16", "LMC-SMP-34", "LMC-SMP-71"}


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{path.name}: fingerprint differs")
    return data


def retrieve_votable(directory, name, position):
    ra, dec = position
    url = f"https://astroarchive.noirlab.edu/api/sia/vohdu?POS={ra:.10f},{dec:.10f}&SIZE=0.004&VERB=3&format=json"
    path = directory / (name + "-vohdu.json")
    if not path.exists():
        for attempt in range(3):
            try:
                with urlopen(url, timeout=40) as response:
                    body = response.read(8 * 2**20 + 1)
                if len(body) > 8 * 2**20:
                    raise ValueError("Archive reply exceeds limit")
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(attempt + 1)
        if "HEADER" not in json.loads(body)[0]:
            raise ValueError("Archive metadata lacks SIA header")
        with path.open("xb") as file:
            file.write(body)
    return url, path.read_bytes()


def candidates(catalog, raw):
    accepted, other = [], []
    rows = json.loads(raw)
    for row in rows[1:]:
        # Preserve stage/version mismatches rather than assume they correspond
        # to a science/mask pair in the version with known lineage.
        f = row.get("filter")
        if (row["proposal"] in catalog["PROGRAMS"] and row["instrument"] == "decam"
                and row["proc_type"] == "instcal" and f and "N662" in f
                and row["prod_type"] in ("image", "dqmask")):
            name = row["archive_filename"].rsplit("/", 1)[-1]
            if name.endswith(("_N662_v1.fits.fz", "_N662_vx.fits.fz", "_N662_req.fits.fz")):
                accepted.append(row)
            else:
                other.append(name)
    return catalog["candidates"](json.dumps([rows[0], *accepted]).encode()), other


def source(catalog, masks, directory, field):
    name = field["target"]
    position = field["positionDegrees"]
    url, payload = retrieve_votable(directory, name, position)
    observations, unsupported = candidates(catalog, payload)
    masks["one"].__globals__["TARGET"] = SkyCoord(*position, unit="deg")
    inputs, missing = [], []
    for (observation, hdu), components in sorted(observations.items()):
        required = (("ooi", "v1"), ("ood", "v1"))
        if any(role not in components for role in required):
            missing.append({"observation": observation, "archiveHdu": hdu,
                            "available": sorted("/".join(role) for role in components)})
            continue
        science, mask = [components[role] for role in required]
        if science["file_dateobs"] != mask["file_dateobs"] or science["proposal"] != mask["proposal"]:
            raise ValueError("Archive metadata disagrees across science/mask")
        inputs.append({"observation": observation, "archiveHduIndexReportedBySia": hdu,
                       "exposureSeconds": science["exposure"], "ooi": dict(archiveName=science["name"],
                       parentFileMd5=science["md5sum"]), "ood": dict(archiveName=mask["name"],
                       parentFileMd5=mask["md5sum"])})
    with ThreadPoolExecutor(max_workers=4) as pool:
        report = list(pool.map(lambda row: masks["one"](directory, row), inputs))
    return {"target": name, "positionDegrees": position, "query": url,
            "siaSha256": sha256(payload).hexdigest(), "unmatchedCandidates": missing,
            "unsupportedArchiveNames": sorted(set(unsupported)), "detectorMeasurements": report}


def main(directory, fields_file, catalog_script, masks_script, output):
    fields = json.loads(pinned(fields_file, FIELDS))["fields"]
    pinned(catalog_script, CATALOG)
    pinned(masks_script, MASK)
    catalog = runpy.run_path(str(catalog_script))
    masks = runpy.run_path(str(masks_script))
    reports = [source(catalog, masks, directory, row) for row in fields if row["target"] in TARGETS]
    assert len(reports) == 3
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump({"schema": "BKL046_N662_THREE_INDEPENDENT_NEBULAE_SATURATION_FLAGS_V1",
                   "fieldsSha256": FIELDS, "siaHelperSha256": CATALOG, "maskHelperSha256": MASK,
                   "reports": reports, "exactStackContributionListVerified": False, "scientificClosure": False},
                  file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
