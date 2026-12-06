"""Retrieve one CCD per matching science/mask pair in the NOIRLab HDU search."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlsplit
from urllib.request import urlopen

SIA = "75305186febbd9266bdebb8070a1e60a34cda959e44850b7774f90c9e90025a8"
ARCHIVE = "astroarchive.noirlab.edu"
PROGRAMS = ("2018A-0909", "2018B-0908")


def candidates(raw):
    rows = json.loads(raw)[1:]
    result = {}
    for row in rows:
        if (row["proposal"] not in PROGRAMS or row["instrument"] != "decam" or row["proc_type"] != "instcal"
                or "N662" not in row["filter"] or row["prod_type"] not in ("image", "dqmask")):
            continue
        name = row["archive_filename"].rsplit("/", 1)[-1]
        m = re.fullmatch(r"(c4d_\d+_\d+)_(ooi|ood)_N662_(v1|vx|req)\.fits\.fz", name)
        if not m:
            raise ValueError(f"Unknown product naming: {name}")
        key = (m[1], row["hdu_idx"])
        by_component = result.setdefault(key, {})
        pair = m[2], m[3]
        if pair in by_component:
            raise ValueError("Duplicate candidate version")
        by_component[pair] = row | {"name": name}
    return result


def retrieve(work, row):
    url = row["url"]
    host = urlsplit(url)
    if host.hostname != ARCHIVE or host.scheme != "https":
        raise ValueError("Unexpected archive URL")
    expected = f"/api/retrieve/{row['md5sum']}/"
    if host.path != expected or host.query != f"hdus=0,{row['hdu_idx']}":
        raise ValueError("Expected fixed archive file and one CCD")
    filename = row["name"].replace(".fits.fz", f"-hdu{row['hdu_idx']:02}.fits")
    path = work / filename
    if not path.exists():
        for attempt in range(3):
            try:
                with urlopen(url, timeout=45) as response:
                    native = response.read(36_000_001)
                if not native.startswith(b"SIMPLE  =") or len(native) > 36_000_000:
                    raise ValueError("Expected a limited archive FITS reply")
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(attempt + 1)
        with path.open("xb") as file:
            file.write(native)
    data = path.read_bytes()
    return dict(localFile=filename, archiveName=row["name"], url=url, parentFileMd5=row["md5sum"],
                selectedHdu=row["hdu_idx"], bytes=len(data), sha256=sha256(data).hexdigest())


def main(work, output):
    raw = (work / "vohdu.json").read_bytes()
    if sha256(raw).hexdigest() != SIA:
        raise ValueError("Archive query snapshot differs")
    subset = candidates(raw)
    matched, missing, jobs = {}, [], []
    for key, components in sorted(subset.items()):
        required = (("ooi", "v1"), ("ood", "v1"))
        if all(role in components for role in required):
            matched[key] = {"exposureSeconds": components[required[0]]["exposure"],
                            "archiveDateUtc": components[required[0]]["file_dateobs"],
                            "proposal": components[required[0]]["proposal"]}
            jobs.extend((key, role, components[role]) for role in required)
        else:
            missing.append({"observation": key[0], "selectedArchiveHdu": key[1],
                            "available": sorted("/".join(role) for role in components)})
    assert len(matched) == 15 and len(missing) == 2
    with ThreadPoolExecutor(max_workers=4) as pool:
        for (key, role, _), future in zip(jobs, [pool.submit(retrieve, work, case[2]) for case in jobs], strict=True):
            try:
                matched[key][role[0]] = future.result()
            except (OSError, ValueError) as exc:
                matched[key][role[0]] = {"error": type(exc).__name__, "detail": str(exc)}
    result = {
        "schema": "BKL046_SMP31_N662_INDIVIDUAL_ARCHIVE_DETECTORS_V1", "siaHduSha256": SIA,
        "query": "https://astroarchive.noirlab.edu/api/sia/vohdu?POS=77.3342916667,-67.7903333333&SIZE=0.004&VERB=3&format=json",
        "programs": PROGRAMS, "acceptedAsExactStackInputs": False, "noMatchingMasksInSiaHduSearch": missing,
        "exposures": [dict(observation=key[0], archiveHduIndex=key[1], **rec) for key, rec in matched.items()],
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
