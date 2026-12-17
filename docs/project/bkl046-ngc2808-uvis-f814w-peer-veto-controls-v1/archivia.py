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

def usable(sample):
    return (sample[2] & 0xEFFF) in (0, 64) and sample[3] == 1

def main():
    raw = (base / "riscontro.json").read_bytes()
    result = json.loads(raw)
    assert result["totals"] == {"total": 1024}
    points = [point for group in result["groups"].values() for point in group["events"]]
    flags = Counter(point["currentArchivedDQ"] for point in points)
    assert flags == {4096: 1024}
    counts = Counter()
    for point in points:
        closest, = [sample for sample in point["peerSamples"] if sample[:2] == point["nearestXY"]]
        counts.update(nearest=int(usable(closest)), allFour=int(all(map(usable, point["peerSamples"]))))
    assert counts == dict(nearest=1023, allFour=988)
    preserve(base / "sintesi.json", encoded(dict(resultSha256=sha(raw), total=1024, eligible=0,
        exactRuleReadmitted=0, excludedByArchiveFlag=1024, exploratoryPeerOnly=counts,
        eligibleErrorRateEstimable=False, groundTruth=False, scientificClosures=0)))
    names = ("README.md", "protocollo.json", "verifica.py", "riscontro.json", "sintesi.json", "archivia.py")
    members = {name: (base / name).read_bytes() for name in names}
    archive = base / "BKL046-NGC2808-veto-gemella-controlli.zip"
    if not archive.exists():
        with ZipFile(archive, "x", ZIP_DEFLATED) as target:
            for name, value in members.items():
                target.writestr(name, value)
    storage = Path(r"U:\coordinatore-r4-bkl046\DSG-Shared-BKL046-NGC2808-veto-gemella-controlli-v1")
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
