import argparse
import hashlib
import json
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parent


def read(name):
    return json.loads((root / name).read_bytes())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def archive_check(path, expected):
    require(digest(path.read_bytes()) == expected["archiveSha256"], str(path))
    with zipfile.ZipFile(path) as archive:
        files = [member for member in archive.infolist() if not member.is_dir()]
        require(len(files) == expected["archiveMembers"], str(path))
        names = [entry.filename for entry in files
                 if digest(archive.read(entry)) == expected["reportSha256"]]
        require(bool(names), str(path))
        return sorted(names)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive-h", type=Path, required=True)
    parser.add_argument("--archive-k", type=Path, required=True)
    args = parser.parse_args()
    catalog = read("fonti.json")
    docs, hashes = {}, {}
    for entry in catalog["entries"]:
        file = entry["file"]
        data = (root / "fonti" / file).read_bytes()
        stamp = len(data), git_blob(data), digest(data)
        require(stamp == (entry["bytes"], entry["gitBlob"], entry["sha256"]), file)
        require(file not in docs, file)
        docs[file], hashes[file] = json.loads(data), stamp[2]
    require(len(docs) == 17, "Git catalog coverage")
    links = []

    def link(source, field, target):
        value = docs[source + ".json"]
        for part in field.split("."):
            value = value[part]
        require(value == hashes[target + ".json"], (source, field, target))
        links.append(dict(source=source, field=field, target=target, sha256=value))

    link("conoscenza-v67", "sourceMapSha256", "fonti-v67")
    link("rendiconto-v68", "inputsSha256", "fonti-v68")
    for n in range(69, 74):
        previous = f"rendiconto-v{n-1}"
        link(f"rendiconto-v{n}", "previous.reportSha256", previous)
        field = f"residuiV{n-1}" if n < 72 else "previousLedger"
        link(f"rendiconto-v{n}", "inputsSha256." + field, previous)
    link("fonti-v71", "residuiV70.reportSha256", "rendiconto-v70")
    link("fonti-v72", "previousLedger.reportSha256", "rendiconto-v71")
    link("fonti-v73", "previousLedger.reportSha256", "rendiconto-v72")
    link("fonti-v73", "previousLedger.archiveMemberSha256", "rendiconto-v72")
    link("rendiconto-v73", "previous.archiveMemberSha256", "rendiconto-v72")

    v74 = docs["rendiconto-v74.json"]
    require(hashes["rendiconto-v74.json"] ==
            "4eb7a3c8ca22cd8fea89fb5c736ad99dced5ea08a6497c374f1d50ccc79fd1ad",
            "v74 anchor to the later audit")
    reports = []
    for expected, entry in zip(v74["evidence"], read("evidenze.json"), strict=True):
        data = (root / "evidenze" / entry["file"]).read_bytes()
        require((entry["path"], entry["commit"], digest(data), git_blob(data)) ==
                (expected["path"], expected["commit"], expected["reportSha256"], entry["gitBlob"]),
                entry["file"])
        names = archive_check(args.archive_h / entry["archiveOnH"], expected)
        require(names == archive_check(args.archive_k / entry["archiveOnK"], expected), entry["file"])
        reports.append(dict(entry, reportSha256=digest(data),
                            archiveSha256=expected["archiveSha256"],
                            archiveMembers=expected["archiveMembers"], matchingMembers=names))
    require(len(reports) == 9, "v74 evidence coverage")

    variants = []
    for archive_name, member in [
        ("BKL046-requisiti-residui-v72.zip", "rendiconto-VM-v72.json"),
        ("DSG-Shared-BKL046-Conoscenza-saturazione-v10-residui-v72-ea4be7b97e65/"
         "BKL046-Conoscenza-v10-e-rendiconto-v72.zip",
         "bkl046-residual-requirements-v72/rendiconto-VM-v72.json"),
    ]:
        archive_path = args.archive_h / archive_name
        with zipfile.ZipFile(archive_path) as archive:
            variants.append(dict(archive=archive_name, archiveSha256=digest(archive_path.read_bytes()),
                                 member=member, memberSha256=digest(archive.read(member))))
    requested = v74["parentV72Sha256"]
    observed = hashes["rendiconto-v72.json"]
    require(variants[1]["memberSha256"] == observed, "published v72 archive variant")
    require(requested not in {observed, *(row["memberSha256"] for row in variants)},
            "v74 parent disposition must be revisited")
    print(json.dumps({
        "schema": "BKL046_LEDGER_V65_V74_AUDIT_V1",
        "sourceRef": catalog["ref"],
        "verifiedGitFiles": len(docs) + len(reports),
        "verifiedLinks": links,
        "v74Evidence": reports,
        "v74Predecessor": {"status": "UNRESOLVED_EXACT_BYTES", "sha256Expected": requested,
                           "publishedV72Sha256": observed, "archivedVariantsExamined": variants},
        "scientificClosuresAdded": 0,
        "nativeTrialsStarted": 0,
    }, indent=2))


if __name__ == "__main__":
    main()
