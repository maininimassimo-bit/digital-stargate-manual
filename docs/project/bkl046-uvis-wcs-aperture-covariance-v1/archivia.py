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
    assert result["conditionalIndependentErrModel"] and not result["empiricalCovariance"]
    assert result["scientificClosures"]==0
    fields={name:row["summary"] for name,row in result["fields"].items()}
    measures=[row for field in result["fields"].values() for row in field["rows"] if row["status"]=="MEASURED"]
    assert len(measures)==458 and all(row["sigmaRatio"]>1.05 for row in measures)
    assert sum(len(field["rows"]) for field in result["fields"].values())==864
    preserve(base/"sintesi.json",encoded(dict(fields=fields,measured=458,notMeasured=406,
        sigmaRatioRange=[min(r["sigmaRatio"] for r in measures),max(r["sigmaRatio"] for r in measures)],
        resultSha256=sha(raw),scientificClosures=0)))
    names = ("README.md", "protocollo.json", "protocollo.sha256", "verifica.py", "riscontro.json", "sintesi.json", "archivia.py")
    members = {name: (base / name).read_bytes() for name in names}
    archive = base / "BKL046-UVIS-covarianza-WCS-aperture.zip"
    if not archive.exists():
        with ZipFile(archive, "x", ZIP_DEFLATED) as target:
            for name, value in members.items():
                target.writestr(name, value)
    storage = Path(r"U:\coordinatore-r4-bkl046\DSG-Shared-BKL046-UVIS-covarianza-WCS-aperture-v1")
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
