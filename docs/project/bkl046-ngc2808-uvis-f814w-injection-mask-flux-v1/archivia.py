import json
from collections import Counter, defaultdict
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
    assert result["guestExit"] == result["scientificClosures"] == 0
    assert len(result["outcomes"]) == 118
    by_condition = defaultdict(Counter)
    for row in result["outcomes"]:
        key = f"{row['label']}/{row['footprint']}/{row['amplitude']}"
        o = row["result"]
        by_condition[key].update(injected=1, generated=int(o["generated"]),
            nearestReadmitted=int(o["nearestReadmitted"]), fourReadmitted=int(o["fourReadmitted"]),
            anyNeighborVeto=int(o["neighborVetoCount"]>0))
    assert len(by_condition) == 32
    summary = dict(counts=result["counts"], byCondition=by_condition, resultSha256=sha(raw),
                   scientificClosures=0, photometryMeasured=False)
    flux_path=base/"riscontro-flusso.json"
    flux=json.loads(flux_path.read_bytes())
    assert flux["originalMaskReplaySha256"]==sha(raw)
    assert flux["scientificClosures"]==0 and len(flux["trials"])==118
    summary.update(flux=flux["summary"],fluxSha256=sha(flux_path.read_bytes()))
    baseline=flux["summary"]["recomputed"]
    summary["heldOutHypothesis"]={name:dict(
        noAdditionalPersistentPairs=flux["summary"][name]["persistentPairsWithinFivePct"]==baseline["persistentPairsWithinFivePct"],
        increasedTransientLeakage=flux["summary"][name]["transientLeakedElectrons"]>baseline["transientLeakedElectrons"]
    ) for name in ("nearest","four")}
    preserve(base / "sintesi.json", encoded(summary))
    names = ("README.md","protocollo.json","pianifica.py","iniezioni.json","inputs.json",
             "replay.py","run.sh","avvia.ps1","crea-seed.py","avvio.json","verifica.py","riscontro.json",
             "sintesi.json","archivia.py","griglia.json","riscontro-flusso.json","verifica-flusso.py")
    names += tuple(f"export/{file.name}" for file in sorted((base/"export").iterdir()))
    sources = {name: (base/name).read_bytes() for name in names}
    archive = base/"BKL046-NGC2808-veto-iniezioni-drizzle.zip"
    if not archive.exists():
        with ZipFile(archive,"x",ZIP_DEFLATED) as target:
            for name, value in sources.items():
                target.writestr(name,value)
    data = archive.read_bytes()
    storage = Path(r"U:\coordinatore-r4-bkl046\DSG-Shared-BKL046-NGC2808-veto-iniezioni-drizzle-v1")
    storage.mkdir(exist_ok=True)
    preserve(storage/archive.name,data)
    for path in (archive,storage/archive.name):
        with ZipFile(path) as check:
            assert check.namelist()==list(sources)
            assert all(check.read(name)==value for name,value in sources.items())
    receipt = encoded(dict(archive=archive.name,sha256=sha(data),copies=2,
                           members={name:sha(value) for name,value in sources.items()}))
    for folder in (base,storage):
        preserve(folder/"custodia.json",receipt)
    print(sha(data))

if __name__=="__main__":
    main()
