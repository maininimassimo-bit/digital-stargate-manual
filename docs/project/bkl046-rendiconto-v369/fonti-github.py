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
BASE = "a95aacc14485a9a17485942c273ec7ba7b95a9ce"
HEAD = "86f3d91eefb35eea8d5f215a205f62a784e3c622"
PREFIX = "docs/project/bkl046-"
INTERVAL = [
    ("e9fa9d9459137d513a4f900a2d131d4573141a71", "r18-r2-restricted-token-ntfs-acl-20261209", "BKL046-R18-R2-Custodia-ACL-Token-Ristretti-20261209.zip"),
    ("4895bb134ec8f6b32c6e42abafe390a39f0f8912", "r18-r2-signed-consumption-journal-20261209", "BKL046-R18-R2-Custodia-Registro-Consumo-20261209.zip"),
    ("2e5d7a78d7265c33b28f82a854b7c766f38f52a5", "r18-r2-journal-issuer-integration-20261209", "BKL046-R18-R2-Emittente-Registro-Consumo-20261209.zip"),
    ("00cd2b3279285779185ac90674c387fd8f7fcede", "r18-r2-worker-byte-binding-20261209", "BKL046-R18-R2-Emittente-Worker-Verificato-20261209.zip"),
    ("fc31efefd1e0d20beb06ff85c8b40de4a0be5bcd", "ztf-diffuse-correlated-residuals-20261209", "BKL046-ZTF-Fondo-Residui-Correlati-20261209.zip"),
    ("016a8f795b7746a50367e47529aa43a8e6e219e0", "ztf-diffuse-residual-transfer-20261209", "BKL046-ZTF-Fondo-Residui-Trasferimento-20261209.zip"),
    ("86f3d91eefb35eea8d5f215a205f62a784e3c622", "ztf-diffuse-residual-calibration-20261209", "BKL046-ZTF-Fondo-Residui-Calibrazione-20261209.zip"),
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
    work.extend((BASE, PREFIX+"rendiconto-v368/finali/"+name, "v368/"+name)
                for name in ("conoscenza-v368.json", "rendiconto-v368.json"))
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

