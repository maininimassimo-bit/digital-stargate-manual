from hashlib import sha256,file_digest
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED,ZipFile

PINS={
    "BKL046-WFC3-Gaia-anello-ripetibilita-v1.zip":"434cc289fa3dcbd08d22f53d10611c948b5b6d8f1c5d5f4bb126f1a83ee3e782",
    "BKL046-WFC3-GD153-visite-puntate-v1.zip":"53651924f27b876d590395077ea7242f828ab38a72c337d9e680254059d4c19c",
}
def sha(raw):
    return sha256(raw).hexdigest()
def write(target,value):
    with target.open("xb") as f:
        f.write(value)
def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()

def main():
    root,mirror,*paths=map(Path,sys.argv[1:])
    if len(paths)!=len(PINS) or {p.name for p in paths}!=set(PINS):
        raise ValueError("Input archive inventory differs")
    verified={}
    for path in paths:
        with path.open("rb") as f:
            pin=file_digest(f,"sha256").hexdigest()
        if pin!=PINS[path.name]:
            raise ValueError(f"Input archive differs: {path.name}")
        verified[path.name]=dict(sha256=pin,bytes=path.stat().st_size)
    write(root/"ingressi.json",encode(verified))
    members={n:(root/n).read_bytes() for n in ("README.md","analizza.py","protocollo.json","ingressi.json",
        "archivia.py","riscontro.json","replay.json")}
    if members["riscontro.json"]!=members["replay.json"]:
        raise ValueError("Reported replay differs")
    if json.loads(members["riscontro.json"])["protocolSha256"]!=sha(members["protocollo.json"]):
        raise ValueError("Protocol binding differs")
    name="BKL046-WFC3-GD153-anello-trasferimento-v1.zip"
    local=root/name
    mirror.mkdir(exist_ok=True)
    with ZipFile(local,"x",ZIP_DEFLATED) as z:
        for n,raw in members.items():
            z.writestr(n,raw)
    raw=local.read_bytes()
    write(mirror/name,raw)
    for archive in (local,mirror/name):
        if archive.read_bytes()!=raw:
            raise ValueError("Archive copy differs")
        with ZipFile(archive) as z:
            if z.namelist()!=list(members) or any(z.read(n)!=b for n,b in members.items()):
                raise ValueError("Archive member differs")
    print(sha(raw),len(members))
    write(root/"custodia.json",encode(dict(archive=name,sha256=sha(raw),verifiedCopies=2,
                       members={n:sha(raw) for n,raw in members.items()})))
if __name__=="__main__":
    main()

