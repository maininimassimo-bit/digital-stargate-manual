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
BASE = "cfadbed485b0460cbf7bf7c7bc077fe35f84eae7"
HEAD = "ae27ff858cdd53b3db4705195ec81b7ffdab155e"
PREFIX = "docs/project/bkl046-"
INTERVAL = [
    ("b287ef4016ee5a7357e361edb80c686d66be8224", "r18-r2-rq-process-instance-20261209", "BKL046-R18-R2-Testimone-RQ-Identita-Processo-20261209.zip"),
    ("5cc2c18bfc82efc28d8dc7ed6b0b004d3e68dca2", "r18-r2-rq-signed-custody-20261209", "BKL046-R18-R2-Testimone-RQ-Custodia-Firmata-20261209.zip"),
    ("99581fc955b4a860f2d0c386d4bf9f48fa9f9082", "r18-r2-rq-durable-custody-20261209", "BKL046-R18-R2-Testimone-RQ-Recupero-Custodia-20261209.zip"),
    ("ebe89b600e0b5468a56ce2f93053ed998a8eec5b", "r18-r2-rq-second-volume-recovery-20261209", "BKL046-R18-R2-Testimone-RQ-Registro-Separato-20261209.zip"),
    ("29c85af8bb573ef4916b82feb0250e6a097e312b", "r18-r2-rq-one-shot-permit-20261209", "BKL046-R18-R2-Testimone-RQ-Permesso-Monouso-20261209.zip"),
    ("75b174f4b09a60d115bce425c632ec3b450528c0", "ic1805-gaussian-moffat-recovery-20261209", "BKL046-CFA-IC1805-Recupero-Flusso-Moffat-20261209.zip"),
    ("ae27ff858cdd53b3db4705195ec81b7ffdab155e", "m8-empirical-green-profile-20261209", "BKL046-CFA-M8-IC1805-Profilo-Empirico-20261209.zip"),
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
    work.extend((BASE, PREFIX+"rendiconto-v367/finali/"+name, "v367/"+name)
                for name in ("conoscenza-v367.json", "rendiconto-v367.json"))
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
    report = dict(repository=REPO, base=BASE, head=HEAD, lineage=lineage, archives=archives, files=sources)
    with (root/"fonti.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2)
        out.write("\n")
    print("SOURCES", len(sources), "MATCHED_ARCHIVE_PAIRS", len(archives))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
