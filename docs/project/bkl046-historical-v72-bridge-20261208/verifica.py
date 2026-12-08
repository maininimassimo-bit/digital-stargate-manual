from io import BytesIO
import hashlib
import json
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parent


def read(name):
    return json.loads((root / name).read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


versions = (69, 70, 71, 72, 74)
paths = {n: f"originali/rendiconto-VM-v{n}.json" for n in versions}
hashes = {n: sha((root / path).read_bytes()) for n, path in paths.items()}
ledgers = {n: read(path) for n, path in paths.items()}
require(hashes[74] == "4eb7a3c8ca22cd8fea89fb5c736ad99dced5ea08a6497c374f1d50ccc79fd1ad",
        "v74 anchor to the later verified chain")
links = []
for current, previous in zip(versions[1:], versions[:-1], strict=True):
    expected = (ledgers[current]["parentV72Sha256"] if current == 74
                else ledgers[current]["previous"]["sha256"])
    require(expected == hashes[previous], (current, previous))
    links.append({"from": current, "to": previous, "sha256": expected})

note = (root / "originale-v72.md").read_bytes()
note_blob = "23addfc0de9e98efa31902acdce8cc3b9825eb69"
require(blob(note) == note_blob and hashes[72].encode() in note, "historic GitHub note")
original_zip = root / "originali/BKL046-rendiconto-VM-v72.zip"
with zipfile.ZipFile(original_zip) as archive:
    require(archive.namelist() == ["LEGGIMI.md", "rendiconto-VM-v72.json"], "original archive layout")
    require(archive.read("LEGGIMI.md") == note, "archived historic note")
    require(sha(archive.read("rendiconto-VM-v72.json")) == hashes[72], "archived historic ledger")

reports = []
for expected, item in zip(ledgers[72]["evidence"], read("note.json"), strict=True):
    path = item["path"]
    require(path == expected["path"] and item["ref"] == ledgers[72]["source"]["deltaHead"], path)
    data = (root / "note" / item["name"]).read_bytes()
    require(sha(data) == expected["docSha256"] and blob(data) == item["blob"], path)
    package = root / "archivi" / expected["archive"]
    require(sha(package.read_bytes()) == expected["archiveSha256"], package.name)
    embedded = 0
    with zipfile.ZipFile(package) as archive:
        members = [record for record in archive.infolist() if not record.is_dir()]
        require(len(members) == len(expected["archiveMembers"]), package.name)
        actual = {}
        for member in members:
            contents = archive.read(member)
            actual[member.filename] = sha(contents)
            if member.filename.lower().endswith(".zip"):
                with zipfile.ZipFile(BytesIO(contents)) as inner:
                    for part in inner.infolist():
                        if not part.is_dir():
                            with inner.open(part) as stream:
                                while stream.read(1024 * 1024):
                                    pass
                            embedded += 1
        require(actual == expected["archiveMembers"], package.name)
    require(embedded == expected["embeddedMembersVerified"], package.name)
    reports.append(dict(item, docSha256=sha(data), archive=package.name,
                        archiveSha256=expected["archiveSha256"], members=len(members),
                        embeddedMembers=embedded))

summary = {
    "verifiedNotes": len(reports),
    "verifiedArchives": len(reports),
    "archivedMembers": sum(row["members"] for row in reports),
    "embeddedMembers": sum(row["embeddedMembers"] for row in reports),
}
require(summary == ledgers[72]["readback"], "historical coverage")
print(json.dumps({
    "schema": "BKL046_HISTORIC_LEDGER_BRIDGE_V1",
    "status": "EXACT_ORIGINAL_VERIFIED",
    "v72OriginalSha256": hashes[72],
    "v72OriginalArchiveSha256": sha(original_zip.read_bytes()),
    "historicalGitHubNote": {
        "path": "docs/project/BKL-046-RENDICONTO-RESIDUI-VM-v72.md",
        "commit": "fe821474d608a0ab34730e14e3dc26bd177c383d",
        "gitBlob": note_blob, "sha256": sha(note),
    },
    "links": links,
    "summary": summary,
    "reports": reports,
    "nativeTrialsStarted": 0,
    "scientificClosuresAdded": 0,
}, indent=2))
