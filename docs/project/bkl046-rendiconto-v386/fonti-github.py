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
BASE = "a8052bef1ff1c9c44cc716c5465a8f7264c8fc35"
HEAD = "3f57ffad4778c1c009cbd74e18c29f5a0c688e06"
PREFIX = "docs/project/bkl046-"
INTERVAL = [
    ("d4c5b6c22022e9adc96fe80551f84b7d20f3e1a9", "mars-s08-orientation-build-1723-20261209", "BKL046-MARS-S08-Geometria-Soggetto-ZTF-20261209.zip"),
    ("fdf37b9f3c15bf87ea93ecff1a5ed4588df08067", "m20-ztf-reference-mosaic-support-20261209", "BKL046-M20-ZTF-Riferimenti-Campo-20261209.zip"),
    ("a9506b28cb7575fcf31bdeccde2c0dab123e9164", "m20-ztf-reference-detection-flags-redundancy-20261209", "BKL046-M20-ZTF-Riferimento-DQ-20261209.zip"),
    ("61bea937cf350da209bd380f1936643d9f6ccfb1", "m20-ztf-catalog-position-20261209", "BKL046-M20-ZTF-Verifica-Identita-Celeste-20261209.zip"),
    ("4c72a89df15624ee44197065d833d7076506728c", "m20-ztf-two-epochs-20261209", "BKL046-M20-ZTF-Epoche-Indipendenti-20261209.zip"),
    ("33488443b5e92945ec3c5ee29d70337e2f73cd9b", "m20-ztf-dq-detector-20261209", "BKL046-M20-ZTF-Lacune-DQ-20261209.zip"),
    ("46ab621089d087ec27f0a072ed36a01663cb0a8e", "m20-decam-ztf-gap-coverage-20261209", "BKL046-M20-DECam-Riscontro-Lacune-ZTF-20261209.zip"),
    ("dffef60238a7c370bf4a38d272c78cf32db76cc9", "m20-decam-instcal-dq-20261209", "BKL046-M20-DECam-InstCal-Lacune-20261209.zip"),
    ("3f57ffad4778c1c009cbd74e18c29f5a0c688e06", "m20-decam-cross-night-contrast-20261209", "BKL046-M20-DECam-Contrasto-Tra-Notti-20261209.zip"),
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
    work.extend((BASE, PREFIX+"rendiconto-v385/finali/"+name, "v385/"+name)
                for name in ("conoscenza-v385.json", "rendiconto-v385.json"))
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
    parent_archive = "BKL046-Rendiconto-v385-Gaia-Covarianza-20261209.zip"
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