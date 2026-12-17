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
    from statistics import median
    assert result["scientificClosures"]==0 and result["sourceVarianceReplayIdentical"]
    assert result["heldoutVarianceUsedInPrediction"] is False
    assert result["trainingPairsAndTilesDisjoint"] and len(result["heldOutResults"])==3264
    fractional=[v for key,v in result["summary"].items() if "/0,0/" not in key]
    assert len(fractional)==48
    names=("outputDiagonal","sharedInputDiagonal","trainedFull")
    medians={name:median(row[name]["p90RelativeError"] for row in fractional) for name in names}
    better={name:sum(row[name]["p90RelativeError"]<row["outputDiagonal"]["p90RelativeError"] for row in fractional)
             for name in names[1:]}
    assert better==dict(sharedInputDiagonal=48,trainedFull=48)
    trained_better=sum(row["trainedFull"]["p90RelativeError"]<row["sharedInputDiagonal"]["p90RelativeError"]
                       for row in fractional)
    assert trained_better==27
    preserve(base/"sintesi.json",encoded(dict(fractionalArms=48,medianP90RelativeError=medians,
        betterThanOutputDiagonal=better,trainedBetterThanInputDiagonal=trained_better,
        resultSha256=sha(raw),scientificClosures=0)))
    names = ("README.md", "protocollo.json", "protocollo.sha256", "verifica.py", "riscontro.json", "sintesi.json", "archivia.py")
    members = {name: (base / name).read_bytes() for name in names}
    archive = base / "BKL046-M8-M20-covarianza-previsione.zip"
    if not archive.exists():
        with ZipFile(archive, "x", ZIP_DEFLATED) as target:
            for name, value in members.items():
                target.writestr(name, value)
    storage = Path(r"U:\coordinatore-r4-bkl046\DSG-Shared-BKL046-M8-M20-covarianza-previsione-v1")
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
