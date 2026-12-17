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
BASE = "d69793babbcd116634a62d25ae1a607db833f6bf"
HEAD = "65635854f1a9786e25fe6759da9283e4bb1471ea"
PREFIX = "docs/project/bkl046-"
INTERVAL = [
    ("ecdfff839dd40723683224c48333ac0f0480223b", "ztf-m20-vphas-mask-coverage-20261209", "BKL046-ZTF-Fondo-Residui-M20-Protezione-VPHAS-20261209.zip"),
    ("dc48f2a1f2406dbaebe684dd99899e9d522f7d0c", "ztf-m20-vphas-complementary-pair-20261209", "BKL046-ZTF-Fondo-Residui-M20-Complemento-VPHAS-20261209.zip"),
    ("41157fe5af186155515e3475c00e59cc10af1d2d", "ztf-m20-vphas-complementary-pixels-20261209", "BKL046-ZTF-Fondo-Residui-M20-Complemento-Pixel-20261209.zip"),
    ("b478fc5df8fab14a4f60e9a2f282d6dfa5d1061c", "ztf-m20-vphas-alternates-native-confidence-20261209", "BKL046-ZTF-Fondo-Residui-M20-Alternativi-VPHAS-20261209.zip"),
    ("4458a018036706a248fde2eb1fc503a11ee19b58", "ztf-m20-vphas-alternates-science-masks-20261209", "BKL046-ZTF-Fondo-Residui-M20-Alternativi-Science-20261209.zip"),
    ("64d4de673595a82eb0cd1a3ba8db90d3938f167f", "ztf-m20-joint-differential-sky-20261209", "BKL046-ZTF-Fondo-Residui-M20-Modello-Differenziale-20261209.zip"),
    ("65635854f1a9786e25fe6759da9283e4bb1471ea", "ztf-m20-robust-differential-sky-20261209", "BKL046-ZTF-Fondo-Residui-M20-Modello-Robusto-20261209.zip"),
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
    work.extend((BASE, PREFIX+"rendiconto-v370/finali/"+name, "v370/"+name)
                for name in ("conoscenza-v370.json", "rendiconto-v370.json"))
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

