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
BASE = "05eb3045563b3d0f46d5cf800cb685e7abc0a60c"
HEAD = "e7d04c09e7a612ec23c36f2c2e50b44ee4f87be8"
PREFIX = "docs/project/bkl046-"
INTERVAL = [
    ("3fa7a5d5851ff1408146e9c3c6ff3f1a33785314", "ztf-diffuse-calibration-pairings-20261209", "BKL046-ZTF-Fondo-Residui-Abbinamenti-20261209.zip"),
    ("ec3ec1e7aed0d8adf9e193a3f6dec5844a271be3", "ztf-m20-wide-dq-coverage-20261209", "BKL046-ZTF-Fondo-Residui-M20-1800-20261209.zip"),
    ("39f7b3660c8e7386c6559eed215fd6e61115cde6", "ztf-m20-2019-dq-cohort-20261209", "BKL046-ZTF-Fondo-Residui-M20-2019-20261209.zip"),
    ("6963f03488d2ef3e27c85507f9587bc6623fdc6f", "ztf-m20-sky-detector-dq-20261209", "BKL046-ZTF-Fondo-Residui-M20-DQ-Sky-20261209.zip"),
    ("722d484967582cdbfd7895178729ea855920d606", "ztf-m20-sky-background-prediction-20261209", "BKL046-ZTF-Fondo-Residui-M20-Previsione-Cielo-20261209.zip"),
    ("7a560fe34b218f38be6b3e8e36ff07abb336754e", "ztf-m20-sky-background-protection-20261209", "BKL046-ZTF-Fondo-Residui-M20-Protezione-Cielo-20261209.zip"),
    ("e7d04c09e7a612ec23c36f2c2e50b44ee4f87be8", "ztf-m20-shassa-training-mask-20261209", "BKL046-ZTF-Fondo-Residui-M20-Protezione-SHASSA-20261209.zip"),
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
    work.extend((BASE, PREFIX+"rendiconto-v369/finali/"+name, "v369/"+name)
                for name in ("conoscenza-v369.json", "rendiconto-v369.json"))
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

