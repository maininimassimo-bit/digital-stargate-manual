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
BASE = "fe4384436e902609dfe2921188df66641ce98cff"
HEAD = "0e6ce4586d578367d0c1ba09fc75f4e053230b1e"
PREFIX = "docs/project/bkl046-"
INTERVAL = [
    ("b4d6e7989b34edf46ad95e5129f9efe819c76eab", "orion-drizzle-pixfrac-fixed-support-transfer-20261209", "BKL046-Orion-Drizzle-Pixfrac-Supporto-Identico-20261209.zip"),
    ("399f7a9d88595be3ebdcc55de605fd5532c3bd70", "orion-drizzle-aperture-output-covariance-20261209", "BKL046-Orion-Drizzle-Covarianza-Aperture-20261209.zip"),
    ("bd7026b1c9f602459423f91890b3c1654d6f88c1", "orion-drizzle-aperture-linear-covariance-20261209", "BKL046-Orion-Drizzle-Covarianza-Lineare-20261209.zip"),
    ("848354a67912e833abfd0ba13fd68e91d8c04427", "m20-diffuse-mask-frozen-real-donors-20261209", "BKL046-M20-Fondo-Diffuso-Maschera-Datori-Fissa-20261209.zip"),
    ("0e6ce4586d578367d0c1ba09fc75f4e053230b1e", "m20-vphas-mask-joint-differential-20261209", "BKL046-M20-Fondo-Differenziale-Maschera-VPHAS-20261209.zip"),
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
    work.extend((BASE, PREFIX+"rendiconto-v381/finali/"+name, "v381/"+name)
                for name in ("conoscenza-v381.json", "rendiconto-v381.json"))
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
    parent_archive = "BKL046-Rendiconto-v381-Rumore-Drizzle-20261209.zip"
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