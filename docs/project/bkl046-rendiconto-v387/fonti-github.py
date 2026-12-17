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
BASE = "e2e671ea5d96e30ee881068f125fa1dbd8f55a22"
HEAD = "2af3a7bdc4a61ca7e778fedb6a76cb8842fae4ca"
PREFIX = "docs/project/bkl046-"
INTERVAL = [
    ("842768a58a0e1c8d0c8b4aed212ea17674ef3399", "mars-s08-m20-centered-continuous-20261209", "BKL046-MARS-S08-M20-Centro-Catalografico-20261209.zip"),
    ("eae3c0a886bcd58db131d99c81a0e8e07b89e083", "m20-shassa-centered-reference-20261209", "BKL046-M20-SHASSA-Centro-Catalografico-20261209.zip"),
    ("cd13ed8f37bbc55da5d25f3081ee88f712872e9a", "m20-vphas-centered-pair-20261209", "BKL046-M20-VPHAS-Centro-Catalografico-20261209.zip"),
    ("a41b7d425e2542930b1d2a2b5828d55ca0966693", "m20-vphas-centered-confidence-20261209", "BKL046-M20-VPHAS-Confidenza-Centro-20261209.zip"),
    ("6fe2a741ed137b6466f5249735ffef590268b3cb", "m20-vphas-shassa-held-quadrants-20261209", "BKL046-M20-VPHAS-SHASSA-Morfologia-20261209.zip"),
    ("948f740c5ce4aaef6ac13958c2126ea8f2a0cd2e", "r18-r2-redispatch-consent-20261209", "BKL046-R18-R2-Verifica-Contesto-Consenso-20261209.zip"),
    ("f0caed5c3a03c70953560ccc03bc075034c7d64a", "m20-shassa-spatial-guard-20261209", "BKL046-M20-SHASSA-Separazione-Spaziale-20261209.zip"),
    ("0aade884fe6e105f90328346186c470bbac738a7", "m20-vphas-centered-i-support-20261209", "BKL046-M20-VPHAS-i-Centro-Catalografico-20261209.zip"),
    ("d311fc14383bd5867fd0df97feeb9aca7c934892", "m20-vphas-i-shassa-continuum-holdout-20261209", "BKL046-M20-VPHAS-i-Continuita-SHASSA-20261209.zip"),
    ("90354aec1ee8dee1eb8207b27e1a3a7c9848eac5", "m20-vphas-triple-nominal-psf-20261209", "BKL046-M20-VPHAS-PSF-Tripla-20261209.zip"),
    ("2af3a7bdc4a61ca7e778fedb6a76cb8842fae4ca", "m20-matched-support-psf-morphology-20261209", "BKL046-M20-VPHAS-Modello-PSF-Controllo-20261209.zip"),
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
    work.extend((BASE, PREFIX+"rendiconto-v386/finali/"+name, "v386/"+name)
                for name in ("conoscenza-v386.json", "rendiconto-v386.json"))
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
    parent_archive = "BKL046-Rendiconto-v386-M20-Identita-20261209.zip"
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