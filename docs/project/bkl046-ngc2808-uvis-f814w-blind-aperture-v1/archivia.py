import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

base = Path(__file__).resolve().parent

def sha(raw):
    return sha256(raw).hexdigest()

def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()

def preserve(path, raw):
    if not path.exists():
        with path.open("xb") as handle:
            handle.write(raw)
    assert path.read_bytes() == raw, path

def main():
    raw = (base / "riscontro.json").read_bytes()
    result = json.loads(raw)
    assert result["blindExtractionBeforeMatching"] and result["scientificClosures"] == 0
    known_raw = Path(r"O:\BKL046-NGC2808-veto-iniezioni-drizzle-v1\riscontro-flusso.json").read_bytes()
    assert sha(known_raw) == "b3399080543b04dbe4dda4d709ec40d3d8e3d65ab25b61415748947519e94556"
    known = {row["id"] for row in json.loads(known_raw)["trials"] if row["label"] == "persistent"
             and all(abs(pose["fraction"]["recomputed"]-1)<=0.05 for pose in row["measurements"])}
    matched, = [row["cases"] for row in result["results"] if row["mask"]=="recomputed"]
    blind = {row["id"] for row in matched if row["label"]=="persistent" and all(
             pose["status"]=="MEASURED" and abs(pose["fraction"]-1)<=0.05 for pose in row["poses"])}
    assert len(known) == 47 and len(blind) == 35 and blind <= known
    preserve(base / "sintesi.json", encoded(dict(summary=result["summary"],extractStats=result["extractStats"],
        knownSupportSha256=sha(known_raw), knownSupportOnly=sorted(known-blind), resultSha256=sha(raw),
        recoveredUnderBoth=sorted(blind), calibratedPhotometry=False, scientificClosures=0)))
    names = ("README.md", "protocollo.json", "protocollo.sha256", "verifica.py", "riscontro.json", "sintesi.json", "archivia.py")
    members = {name: (base / name).read_bytes() for name in names}
    archive = base / "BKL046-NGC2808-fotometria-cieca.zip"
    if not archive.exists():
        with ZipFile(archive, "x", ZIP_DEFLATED) as target:
            for name, value in members.items():
                target.writestr(name, value)
    storage = Path(r"U:\coordinatore-r4-bkl046\DSG-Shared-BKL046-NGC2808-fotometria-cieca-v1")
    storage.mkdir(exist_ok=True)
    data = archive.read_bytes()
    preserve(storage / archive.name, data)
    for path in (archive, storage / archive.name):
        with ZipFile(path) as target:
            assert target.namelist() == list(members)
            assert all(target.read(name) == value for name, value in members.items())
    receipt = encoded(dict(archive=archive.name, sha256=sha(data), copies=2,
                           members={name: sha(value) for name, value in members.items()}))
    for folder in (base, storage):
        preserve(folder / "custodia.json", receipt)
    print(sha(data))

if __name__ == "__main__":
    main()
