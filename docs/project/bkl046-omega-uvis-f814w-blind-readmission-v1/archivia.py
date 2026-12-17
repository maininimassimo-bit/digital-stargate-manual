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
    assert result["blindMaskConstruction"] and result["scientificClosures"] == 0
    totals={k:sum(row[k] for row in result["maskChanges"].values()) for k in ("eligibleInterior","nearestOpened","fourOpened")}
    assert totals==dict(eligibleInterior=194934,nearestOpened=142071,fourOpened=128341)
    signals={block["mask"]:{row["id"] for row in block["cases"] if row["label"]=="persistent" and all(
        pose["status"]=="MEASURED" and abs(pose["fraction"]-1)<=0.05 for pose in row["poses"])}
        for block in result["trials"]}
    reference=signals["recomputed"]
    transitions={name:dict(gained=sorted(signals[name]-reference),lost=sorted(reference-signals[name]))
                 for name in ("nearest","four")}
    assert len(reference)==19 and [len(transitions[n]["gained"]) for n in ("nearest","four")]==[2,0]
    assert not any(row["lost"] for row in transitions.values())
    deltas=[]
    for frame,row in result["maskChanges"].items():
        for name in ("nearest","four"):
            leaf=frame.lower().replace("/","-")+f"-{name}.bin"
            assert sha((base/leaf).read_bytes())==row[name+"DeltaSha256"]
            deltas.append(leaf)
    preserve(base / "sintesi.json", encoded(dict(summary=result["summary"],maskTotals=totals,changes=transitions,fieldComparison=result["deltaComparedWithNGC2808"],
        resultSha256=sha(raw),scientificClosures=0)))
    names = ("README.md", "protocollo.json", "protocollo.sha256", "verifica.py", "riscontro.json", "sintesi.json", "archivia.py")
    names += tuple(sorted(deltas))
    members = {name: (base / name).read_bytes() for name in names}
    archive = base / "BKL046-Omega-riammissione-cieca.zip"
    if not archive.exists():
        with ZipFile(archive, "x", ZIP_DEFLATED) as target:
            for name, value in members.items():
                target.writestr(name, value)
    storage = Path(r"U:\coordinatore-r4-bkl046\DSG-Shared-BKL046-Omega-riammissione-cieca-v1")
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
