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
    assert result["scientificClosures"]==result["nativeExecutions"]==0
    assert result["sources"]==23 and result["externalAdmittedVisits"]==0
    summary={chip:{axis:block["summary"] for axis,block in field.items()} for chip,field in result["chips"].items()}
    population=[row for chip in summary.values() for axis in chip.values() for row in axis.values()]
    assert len(population)==12
    candidates=("complementaryMedian","complementaryNearestThree")
    gains={key:sum(row[key]["p90"]<row["zero"]["p90"] for row in population) for key in candidates}
    assert gains==dict(complementaryMedian=5,complementaryNearestThree=2)
    preserve(base/"sintesi.json",encoded(dict(chips=summary,p90ImprovementsVsZero=gains,
        resultSha256=sha(raw),axis="FILTER_COLOR/3",scientificClosures=0)))
    names = ("README.md", "protocollo.json", "protocollo.sha256", "verifica.py", "riscontro.json", "sintesi.json", "archivia.py")
    members = {name: (base / name).read_bytes() for name in names}
    archive = base / "BKL046-WFC3-EE-spaziale.zip"
    if not archive.exists():
        with ZipFile(archive, "x", ZIP_DEFLATED) as target:
            for name, value in members.items():
                target.writestr(name, value)
    storage = Path(r"U:\coordinatore-r4-bkl046\DSG-Shared-BKL046-WFC3-EE-spaziale-v1")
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
