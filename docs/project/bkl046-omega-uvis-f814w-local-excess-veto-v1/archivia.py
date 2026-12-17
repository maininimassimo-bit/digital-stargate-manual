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
    counts = result["summaries"]
    assert counts["control"] == dict(total=764, keepVeto=754, nearestBefore=737, fourBefore=662,
                                     nearestAfter=6, fourAfter=4)
    assert counts["stellar"] == dict(total=11, keepVeto=0, nearestBefore=11, fourBefore=7,
                                     nearestAfter=11, fourAfter=7)
    assert result["independentValidation"] is False and result["scientificClosures"] == 0
    preserve(base / "sintesi.json", encoded(dict(resultSha256=sha(raw), counts=counts,
        baselineSelectionUsesLocalPeakAndThreshold=True, scientificClosures=0)))
    names = ("README.md", "protocollo.json", "verifica.py", "riscontro.json", "sintesi.json", "archivia.py")
    members = {name: (base / name).read_bytes() for name in names}
    archive = base / "BKL046-Omega-veto-eccesso-locale.zip"
    if not archive.exists():
        with ZipFile(archive, "x", ZIP_DEFLATED) as target:
            for name, value in members.items():
                target.writestr(name, value)
    storage = Path(r"U:\coordinatore-r4-bkl046\DSG-Shared-BKL046-Omega-veto-eccesso-locale-v1")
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
