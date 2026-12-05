from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import subprocess
import sys


HERE = Path(__file__).parent
WORK = HERE.parent
ARCHIVE = Path(r"U:\coordinatore-r4-bkl046")
REPO = "maininimassimo-bit/digital-stargate-manual"
BEFORE_PIN = "b48649f6f5bdab13303e1798d7d307b4f390438fe87665e228887ff5013512bb"
VERSIONS = (*range(392, 413), 433)
AXES = {
    "FILTER_COLOR/1": {
        "versions": [392, 396, 397, 398, 400, 402, 405, 410, 411],
        "observation": "The g and r offsets differ. Matched reductions retain provenance distinctions; a local g offset helped with the held detector and same calibrated exposure.",
        "remaining": "Native channel mapping, admissible detector-specific measured passbands, narrowband evidence, and absolute references on common support.",
    },
    "FILTER_COLOR/2": {
        "versions": [393, 394, 396],
        "observation": "The lone matched Gaia XP spectrum did not explain the band contrast. DES and XP coverage did not provide an independent validation of the paired fields.",
        "remaining": "Test independently measured passband/QE bounds and separate atmospheric transmission from header conventions.",
    },
    "FILTER_COLOR/3": {
        "versions": [395, 404, 407, 408, 409],
        "observation": "The contrast persisted over aperture radii. One fourth-field pair was disjoint; the next passed common geometry and was evaluated with the fixed aperture.",
        "remaining": "Use matched angular support, band-specific PSF and background controls, and a native replay with independent calibrated data.",
    },
    "FILTER_COLOR/4": {
        "versions": [392, 393, 394, 399, 400, 401, 402, 403, 405, 406, 409, 410, 411, 412, 433],
        "observation": "Cross-field transfer failed on qualified NGC5128. Same-exposure g-only correction helped all held CCDs on the available four fields and in both brightness halves. Conditional r still worsened one held fold.",
        "remaining": "Freeze a test on untouched fields and independent catalogue, control source spectra and background, and validate on the admitted native workflow.",
    },
}


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def remote(item):
    commit, path, local = item
    result = subprocess.run(["gh", "api", f"repos/{REPO}/contents/{path}?ref={commit}"],
                            check=True, capture_output=True, timeout=30)
    blob = json.loads(result.stdout)
    actual = b64decode(blob["content"])
    assert blob["path"] == path and blob["size"] == len(local) and actual == local, (commit, path)
    return {"path": path, "sha256": sha256(actual).hexdigest(), "bytes": len(actual)}


def verify_version(version):
    folders = list(WORK.glob(f"BKL046-DECam-*-v{version}"))
    assert len(folders) == 1, (version, folders)
    folder, = folders
    declared = read(folder / f"pubblicazione-v{version}-verificata.json")
    request = read(folder / f"pubblica-v{version}.json")["variables"]["input"]["fileChanges"]["additions"]
    commit = declared["commit"] if "commit" in declared else declared["oid"]
    assert re.fullmatch(r"[a-f0-9]{40}", commit) and len({row["path"] for row in request}) == len(request)
    data = [(commit, row["path"], b64decode(row["contents"])) for row in request]
    local = folder / f"conoscenza-v{version}.json"
    matches = [raw for _, path, raw in data if path.endswith("/" + local.name)]
    assert matches == [local.read_bytes()], version
    archive = Path(declared["archive"]) if "archive" in declared else ARCHIVE / (folder.name + ".zip")
    assert archive.parent == ARCHIVE and archive.is_file()
    archive_pin = digest(archive)
    assert archive_pin == declared["archiveSha256"].lower(), archive
    with ThreadPoolExecutor(max_workers=5) as pool:
        files = list(pool.map(remote, data))
    return {"version": version, "commit": commit, "files": files, "archiveName": archive.name,
            "archiveSha256": archive_pin, "archiveBytes": archive.stat().st_size}


def main(destination):
    baseline = WORK / "BKL046-riconciliazione-DECam-v341/riscontro.json"
    assert digest(baseline) == BEFORE_PIN
    prior = read(baseline)
    axes = prior["axes"]
    for row in axes:
        assert row["scientificClosed"] is False
        if row["id"] in AXES:
            row["followupV434"] = AXES[row["id"]]
    owner = prior["ownerCriteria"]
    assert all(row["status"] == "NOT_YET_SATISFIED" for row in owner)
    assert len(axes) == 25 and len(owner) == 19 and prior["scientificClosures"] == 0
    versions = [verify_version(version) for version in VERSIONS]
    assert set().union(*(set(row["versions"]) for row in AXES.values())) == set(VERSIONS)
    result = {"schema": "BKL046_DECAM_RECONCILIATION_V434", "priorSha256": BEFORE_PIN,
              "scope": prior["scopeCarriedForward"], "axes": axes, "ownerCriteria": owner,
              "readbacks": versions, "remoteFilesVerified": sum(len(row["files"]) for row in versions),
              "archivesVerified": len(versions), "scientificClosures": 0}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2, sort_keys=True, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])

