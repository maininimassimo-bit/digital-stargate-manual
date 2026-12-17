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
    assert len(result["trials"])==504 and result["verifiedHistoricalCheckerboardFolds"]==144
    assert result["scientificClosures"]==0
    assert all(not model["passed"] for row in result["trials"] for model in row["models"].values())
    joint=[row for row in result["trials"] if all(row["injectedCv"].values())]
    assert len(joint)==61 and sum(row["profile"]=="broadCorner" for row in joint)==12
    loss=[-row["models"]["plane"]["relativeFluxError"] for row in joint]
    preserve(base/"sintesi.json",encoded(dict(summary=result["summary"],jointPassButSignalLost=joint,
        minJointFluxLoss=min(loss),maxJointFluxLoss=max(loss),fieldComparison=result["fieldComparison"],
        resultSha256=sha(raw),scientificClosures=0)))
    names = ("README.md", "protocollo.json", "protocollo.sha256", "verifica.py", "riscontro.json", "sintesi.json", "archivia.py")
    members = {name: (base / name).read_bytes() for name in names}
    archive = base / "BKL046-IC1805-fondo-posizione.zip"
    if not archive.exists():
        with ZipFile(archive, "x", ZIP_DEFLATED) as target:
            for name, value in members.items():
                target.writestr(name, value)
    storage = Path(r"U:\coordinatore-r4-bkl046\DSG-Shared-BKL046-IC1805-fondo-posizione-v1")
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
