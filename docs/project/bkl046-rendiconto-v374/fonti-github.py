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
BASE = "b436fb01e8abce8e0d84f395fe85719938f50bb0"
HEAD = "62f86ec94edff507877b56f7e98be9360a3168e8"
PREFIX = "docs/project/bkl046-"
INTERVAL = [
    ("a221139c1b68c34c31b6cba0331542bfe6f21b6a", "ztf-m20-real-vphas-region-contrasts-20261209", "BKL046-ZTF-Fondo-Residui-M20-Contrasto-Reale-VPHAS-20261209.zip"),
    ("0d357291e07952c1ca5b4eac690867051a2514f1", "ztf-m20-donor-psf-ps1-paired-endpoints-20261209", "BKL046-ZTF-M20-Coppie-PS1-Donatori-Endpoint-20261209.zip"),
    ("2b06ff06a65473ad45dcdb116101a7aa899c2f91", "ztf-m20-donor-psf-contrast-total-20261209", "BKL046-ZTF-M20-Coppie-PS1-Donatori-Contrasto-Totale-20261209.zip"),
    ("dace6905b040bdf6939b4ba720715859a57ae2bc", "ztf-m20-donor-psf-differential-zero-20261209", "BKL046-ZTF-M20-Coppie-PS1-Donatori-Zero-Differenziale-20261209.zip"),
    ("0b62c68ee7b0b53d3a7faa415a2963d2c0c89997", "ztf-orion-psf-differential-zero-transfer-20261209", "BKL046-ZTF-Orione-PSF-Zero-Differenziale-20261209.zip"),
    ("09bc4273d4eecd05823d7719abd92477ea1238cb", "ztf-orion-crowded-psf-coverage-20261209", "BKL046-ZTF-Orione-Coppie-PS1-PSF-20261209.zip"),
    ("62f86ec94edff507877b56f7e98be9360a3168e8", "ztf-orion-expanded-ps1-crowded-psf-20261209", "BKL046-ZTF-Orione-Coppie-PS1-Catalogo-Ampio-20261209.zip"),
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
    work.extend((BASE, PREFIX+"rendiconto-v373/finali/"+name, "v373/"+name)
                for name in ("conoscenza-v373.json", "rendiconto-v373.json"))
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
    parent_archive = "BKL046-Rendiconto-v373-Trasferimento-ZTF-20261209.zip"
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
