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
BASE = "688de0d183e15890139a4100908b298a29ab7bb8"
HEAD = "4b439d6e74ed96eb0dc07a5c159536dd80ed51e6"
PREFIX = "docs/project/bkl046-"
INTERVAL = [
    ("da440ad0ccb2fae14459e1d075eaa5eb02106bc2", "r18-r2-detached-child-desktop-attestation-20261209", "BKL046-R18-R2-Attestazione-Desktop-Figlio-20261209.zip"),
    ("856b9acafea61338f477d45471ef1634ba845485", "r18-r2-retained-broker-runtime-20261209", "BKL046-R18-R2-Custodia-Runtime-Broker-20261209.zip"),
    ("f85d8b0d6a4818696014428761fff878d031f88c", "ztf-cygnus-exact-daophot-product-20261209", "BKL046-ZTF-Cigno-DAOPhot-PSF-20261209.zip"),
    ("2752efdc76eab26b3826b895807c3f590b4b2d73", "r18-r2-private-station-disconnected-preflight-v2-20261209", "BKL046-R18-R2-Diagnosi-Stazione-Privata-v2-20261209.zip"),
    ("963295541a03b617ce2b14e481e06719b5cfd591", "ztf-cygnus-additional-exact-psf-inputs-20261209", "BKL046-ZTF-Cigno-Recupero-PSF-20261209.zip"),
    ("90f94934d1f2b18b657cded16bba91fb8685e4d3", "ztf-cygnus-three-exact-visit-psf-transfer-20261209", "BKL046-ZTF-Cigno-PSF-Tre-Visite-20261209.zip"),
    ("642979b6f39fc32fc88562cf44531255a76c200c", "ztf-cygnus-daophot-exact-central-control-20261209", "BKL046-ZTF-Cigno-DAOPhot-Controllo-Centro-20261209.zip"),
    ("05ebeb9572a3fa5328e9f6914e26db5573aec9a4", "ztf-cygnus-daophot-exact-control-photometry-20261209", "BKL046-ZTF-Cigno-DAOPhot-Effetto-Fotometrico-20261209.zip"),
    ("45ddb42cbd7c3d5b838afc3f85ca8c71685100a9", "ztf-cygnus-four-exact-visit-psf-transfer-20261209", "BKL046-ZTF-Cigno-Quarta-PSF-20261209.zip"),
    ("e994b7477ae6eb21534f566549c8809fa97e0d46", "ztf-orion-original-cutout-corners-20261209", "BKL046-ZTF-Orione-Estensione-Angoli-20261209.zip"),
    ("4b439d6e74ed96eb0dc07a5c159536dd80ed51e6", "ztf-orion-four-visit-differential-zero-transfer-20261209", "BKL046-ZTF-Orione-Zero-Tre-Donatrici-20261209.zip"),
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
    work.extend((BASE, PREFIX+"rendiconto-v375/finali/"+name, "v375/"+name)
                for name in ("conoscenza-v375.json", "rendiconto-v375.json"))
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
    parent_archive = "BKL046-Rendiconto-v375-Cigno-Launcher-20261209.zip"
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
