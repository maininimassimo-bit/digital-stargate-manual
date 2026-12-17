import json,sys
from hashlib import sha256,file_digest
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED

PINS={
 "BKL046-WFC3-GRW70-correzione-epoca-v1":"da641b00e2b36485b33dc2723143da45e3b21c858d3be98e500bb0f6edc13dec",
 "BKL046-WFC3-GD153-controllo-centro-bande-v1":"824efc802063acfe85cd9e9b9c2f6a75b21260389c612b0798e5390a09a1fab5",
}

def sha(raw):
    return sha256(raw).hexdigest()

def write(path,raw):
    with path.open("xb") as f:
        f.write(raw)

def main():
    root,volume,mirror=map(Path,sys.argv[1:])
    for name,digest in PINS.items():
        with (volume/name/(name+".zip")).open("rb") as f:
            if file_digest(f,"sha256").hexdigest()!=digest:
                raise ValueError(f"Parent archive differs: {name}")
    members={n:(root/n).read_bytes() for n in ("README.md","analizza.py","archivia.py","protocollo.json","riscontro.json","replay.json","prepara.py","osservazioni-protocollo.json","osservazioni.json","osservazioni-replay.json","confronta.py","confronto-UVIS1.json","confronto-UVIS1-replay.json")}
    spec=json.loads(members["protocollo.json"])
    for leaf,digest in spec["temporalFits"].items():
        raw=(root/"source"/leaf).read_bytes()
        if sha(raw)!=digest:
            raise ValueError(f"Temporal FITS differs: {leaf}")
        members["source/"+leaf]=raw
    if members["riscontro.json"]!=members["replay.json"] or (
            json.loads(members["riscontro.json"])["protocolSha256"]!=sha(members["protocollo.json"])):
        raise ValueError("Replay or protocol binding differs")
    for name in ("osservazioni","confronto-UVIS1"):
        if members[name+".json"]!=members[name+"-replay.json"]:
            raise ValueError(f"Replay differs: {name}")
    if spec["observedReport"]!=sha(members["osservazioni.json"]):
        raise ValueError("Observed input differs")
    leaf="BKL046-WFC3-GD153-correzione-epoca-v1.zip"
    local=root/leaf
    mirror.mkdir(exist_ok=True)
    with ZipFile(local,"x",ZIP_DEFLATED) as archive:
        for n,data in members.items():
            archive.writestr(n,data)
    raw=local.read_bytes()
    remote=mirror/leaf
    write(remote,raw)
    for p in (local,remote):
        if p.read_bytes()!=raw:
            raise ValueError("Archive copy differs")
        with ZipFile(p) as archive:
            if archive.namelist()!=list(members) or any(archive.read(n)!=data for n,data in members.items()):
                raise ValueError(f"Archive members differ: {p}")
    receipt=dict(archive=leaf,sha256=sha(raw),copies=2,parents=PINS,members={n:sha(v) for n,v in members.items()})
    write(root/"custodia.json",(json.dumps(receipt,indent=2,sort_keys=True)+"\n").encode())
    print(sha(raw),len(members),flush=True)
if __name__=="__main__":
    main()
