"""Read the pinned GitHub interval and reconcile each byte with H and K custody."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import base64
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

REPO = "maininimassimo-bit/digital-stargate-manual"
BASE = "84be9f3550bfe733f2952cdbafe11e54f1a8f259"
HEAD = "4fa7638c1ef79be44690131dd782a596699bcebe"
PREFIX = "docs/project/bkl046-"
INTERVAL = [
    ("7412e14bcca69958f07eba9d9fa386bc952ce3ad", "gaiaxp-acs-calspec-spectral-resolution-sensitivity-20261209", "BKL046-GaiaXP-ACS-Risoluzione-Sensibilita-20261209.zip"),
    ("51c590278ec40623f2775fd7165bb28d26eb4147", "gaia-dr4-acs-calspec-forward-model-20261209", "BKL046-Gaia-DR4-Standard-ACS-20261209.zip"),
    ("a4f62d41d29a76fb1db0e3b6a2a43144152b05dc", "gaia-dr4-acs-observed-20261209", "BKL046-Gaia-DR4-Osservato-ACS-20261209.zip"),
    ("eda5d477b245f57b8dffb40f8428bc4e98c28bca", "gaia-dr4-acs-covariance-20261209", "BKL046-Gaia-DR4-Covarianza-ACS-20261209.zip"),
    ("4fa7638c1ef79be44690131dd782a596699bcebe", "r18-r2-private-station-live-v5-20261209", "BKL046-R18-R2-Lettura-Attributi-Stazione-v5-20261209.zip"),
]


def require(ok, label):
    if not ok:
        raise ValueError(label)


def gh(path):
    return json.loads(subprocess.run(["gh", "api", f"repos/{REPO}/{path}"],
                                     capture_output=True, check=True, timeout=30).stdout)


def source(root, item):
    commit, leaf, rel = item
    obj = gh(f"contents/{leaf}?ref={commit}")
    if obj["size"] > 1024*1024:
        blob = gh(f"git/blobs/{obj['sha']}")
        require(blob["sha"] == obj["sha"] and blob["size"] == obj["size"], "Blob metadata differs")
        payload = blob["content"]
    else:
        payload = obj["content"]
    raw = base64.b64decode("".join(payload.split()), validate=True)
    git = sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
    require(obj["size"] == len(raw) and obj["sha"] == git and obj["path"] == leaf, leaf)
    local = root / "fonti" / rel
    local.parent.mkdir(exist_ok=True, parents=True)
    with local.open("xb") as file:
        file.write(raw)
    return dict(commit=commit, path=leaf, file=rel, bytes=len(raw), sha256=sha256(raw).hexdigest(), gitBlob=git)


def zip_members(raw):
    from io import BytesIO

    with ZipFile(BytesIO(raw)) as archive:
        members = defaultdict(list)
        for obj in archive.infolist():
            if not obj.is_dir():
                value = archive.read(obj)
                members[sha256(value).hexdigest()].append(obj.filename)
        return members


def main(root, h, k):
    span = gh(f"compare/{BASE}...{HEAD}")
    require((span["ahead_by"], span["behind_by"], [x["sha"] for x in span["commits"]])
            == (len(INTERVAL), 0, [x[0] for x in INTERVAL]), "Git interval differs")
    tail = BASE
    lineage = []
    for row in span["commits"]:
        require([p["sha"] for p in row["parents"]] == [tail], "Broken ancestry")
        lineage.append(dict(commit=row["sha"], parent=tail, message=row["commit"]["message"]))
        tail = row["sha"]
    changes = {x["filename"] for x in span["files"]}
    require(all(x["status"] == "added" for x in span["files"]), "Unexpected source changes")
    work = []
    for commit, folder, archive in INTERVAL:
        begin = PREFIX+folder+"/"
        found = sorted(path for path in changes if path.startswith(begin))
        require(bool(found), folder)
        work.extend((commit, path, path.removeprefix(PREFIX)) for path in found)
    require(len(work) == len(changes), "Unmapped commits or paths")
    work.extend((BASE, PREFIX+"rendiconto-v383/finali/"+name, "v383/"+name)
                for name in ("conoscenza-v383.json", "rendiconto-v383.json"))
    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = list(pool.map(lambda item: source(root, item), work))
    archives = []
    for commit, folder, archive in INTERVAL:
        first, second = (base.joinpath(archive).read_bytes() for base in (h, k))
        require(first == second, archive+" copies differ")
        zipped = zip_members(first)
        for source_item in (x for x in sources if x["commit"] == commit):
            candidates = zipped[source_item["sha256"]]
            require(bool(candidates), source_item["file"]+" absent from archive")
            source_item["archive"] = archive
            source_item["members"] = candidates
        archives.append(dict(commit=commit, copies=["H", "K"], file=archive,
                             sha256=sha256(first).hexdigest(), bytes=len(first)))
    parent_archive = "BKL046-Rendiconto-v383-Fondo-Saturazione-20261209.zip"
    first, second = (base.joinpath(parent_archive).read_bytes() for base in (h, k))
    require(first == second, "Prior knowledge archive mismatch")
    zipped = zip_members(first)
    for entry in (x for x in sources if x["commit"] == BASE):
        require(bool(zipped[entry["sha256"]]), entry["file"])
        entry.update(archive=parent_archive, members=zipped[entry["sha256"]])
    parent = dict(file=parent_archive, sha256=sha256(first).hexdigest())
    report = dict(parentArchive=parent, repository=REPO, base=BASE, head=HEAD, lineage=lineage, archives=archives, files=sources)
    with (root/"fonti.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2)
        out.write("\n")
    print("SOURCES", len(sources), "MATCHED_ARCHIVE_PAIRS", len(archives))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))