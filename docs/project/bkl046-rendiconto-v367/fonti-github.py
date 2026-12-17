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
BASE = "f64cb8cece7a345eefe447ae08bf120a4a91b2b9"
HEAD = "3785a20cafe3793836ad435a9af365d14354a5ff"
PREFIX = "docs/project/bkl046-"
INTERVAL = [
    ("9f9c47990a9d39ec8a9cad6ad7baf6abe77c8ed3", "r18-r2-issuer-contention-20261208", "BKL046-R18-R2-Emittente-Contesa-20261208.zip"),
    ("90f468d47276eaa6fb7d41a3d904686f9f191f24", "r18-r2-rq-issuer-recovery-20261208", "BKL046-R18-R2-Emittente-RQ-Arresto-20261208.zip"),
    ("eb31a98c72ebc2d599f635e4b1fa1fd995619f93", "r18-r2-rq-authenticated-intent-20261208", "BKL046-R18-R2-Intento-RQ-Autenticato-20261208.zip"),
    ("41f4100df4d1e16348594607a1507b4f67f10ad3", "r18-r2-rq-integrated-witness-intent-20261208", "BKL046-R18-R2-Intento-RQ-Firma-Integrata-20261208.zip"),
    ("7c87112b346f30407cb75a5ce5a42b24b3eccb49", "r18-r2-rq-witness-custody-authority-20261208", "BKL046-R18-R2-Testimone-RQ-Autorita-Lock-20261208.zip"),
    ("d213431975eefd7f60afcbfd436b123726939ea5", "ia-held-photometric-units-20261208", "BKL046-IA-Unita-Fotometriche-Riservate-20261208.zip"),
    ("0a6115bc28e6ef163eccea364c04b47c176f0d63", "cfa-m8-m20-affine-radii-20261208", "BKL046-CFA-M8-M20-Ordine-Raggi-20261208.zip"),
    ("9308e5d8d101e1595fdc521f70d70fc0630e5ebc", "cfa-m8-m20-flux-recovery-radii-20261208", "BKL046-CFA-M8-M20-Risposta-Raggi-20261208.zip"),
    (HEAD, "r18-r2-rq-ntfs-lock-path-20261209", "BKL046-R18-R2-Testimone-RQ-Identita-Percorso-20261209.zip"),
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
    work.extend((BASE, PREFIX+"rendiconto-v366/finali/"+name, "v366/"+name)
                for name in ("conoscenza-v366.json", "rendiconto-v366.json"))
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
