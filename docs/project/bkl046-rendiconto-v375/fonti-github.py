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
BASE = "5fbc6267e2023431abafc78af828e922a6b44904"
HEAD = "5eaa4f136b2a2884f995c27c723c2b876b9ccc67"
PREFIX = "docs/project/bkl046-"
INTERVAL = [
    ("a5f6bd3c55ec501256c1d9b548344276d8a2f1dc", "ztf-cygnus-crowded-psf-inputs-20261209", "BKL046-ZTF-Cigno-Coppie-PS1-PSF-20261209.zip"),
    ("cf79778e1daf4776842ca7b8c177c6268ccb7051", "ztf-cygnus-crowded-psf-two-visit-zero-20261209", "BKL046-ZTF-Cigno-Coppie-PS1-Due-Visite-20261209.zip"),
    ("b8528f440eba989a88fc2b7b8698ac3f1625159c", "r18-r2-write-restricted-token-diagnostic-20261209", "BKL046-R18-R2-Diagnosi-Restrizione-Scrittura-20261209.zip"),
    ("e538ccdd1d528998b54ef70a0a957667343ced6d", "r18-r2-system-sids-loader-diagnostic-20261209", "BKL046-R18-R2-Diagnosi-SID-Sistema-20261209.zip"),
    ("eb9584f153b84b6ec27cd912a8d36d2cb62f48d7", "r18-r2-child-loader-debug-events-20261209", "BKL046-R18-R2-Traccia-Eventi-Loader-20261209.zip"),
    ("6269cab6d2c4f5d19575cbe94b079d97d539c7f3", "r18-r2-minimal-pe-loader-diagnostic-v2-20261209", "BKL046-R18-R2-Diagnosi-Eseguibile-Minimo-v2-20261209.zip"),
    ("06f7fc4fd78ba6e5f58c72cfa5fe9d0b4f770998", "r18-r2-detached-python-startup-20261209", "BKL046-R18-R2-Diagnosi-Sottosistema-Windows-20261209.zip"),
    ("e88fb484bc95da39a817c77c2968473fc3ea9840", "r18-r2-detached-python-native-import-matrix-20261209", "BKL046-R18-R2-Diagnosi-Import-Nativi-20261209.zip"),
    ("d31ab4ca6499689555499de2aec08e337af28a96", "r18-r2-detached-direct-library-load-20261209", "BKL046-R18-R2-Diagnosi-LoadLibrary-20261209.zip"),
    ("a69405cca0c3b0b7a9d4f27e47a3f67e89240615", "r18-r2-detached-direct-windows-dependency-check-20261209", "BKL046-R18-R2-Diagnosi-Dipendenze-Windows-20261209.zip"),
    ("15eb9bdbbfa754b72be21cc2130e3744134f11ea", "r18-r2-private-desktop-permissions-20261209", "BKL046-R18-R2-Diagnosi-Permessi-Desktop-20261209.zip"),
    ("c6857ad0bad0ac5d8a7e302a14115d94fa40b1a4", "ztf-cygnus-two-visit-psf-zero-transfer-20261209", "BKL046-ZTF-Cigno-Zero-PSF-Trasferimento-Visite-20261209.zip"),
    ("5eaa4f136b2a2884f995c27c723c2b876b9ccc67", "r18-r2-private-station-disconnected-preflight-20261209", "BKL046-R18-R2-Diagnosi-Stazione-Privata-20261209.zip"),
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
    raw = base64.b64decode("".join(obj["content"].split()), validate=True)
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
    work.extend((BASE, PREFIX+"rendiconto-v374/finali/"+name, "v374/"+name)
                for name in ("conoscenza-v374.json", "rendiconto-v374.json"))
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
    parent_archive = "BKL046-Rendiconto-v374-PSF-Zero-20261209.zip"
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
