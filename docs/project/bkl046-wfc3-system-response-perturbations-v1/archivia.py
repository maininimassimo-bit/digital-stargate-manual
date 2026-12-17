from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile,ZIP_DEFLATED
import json,sys

def sha(raw):
    return sha256(raw).hexdigest()

def put(path,payload):
    with path.open("xb") as f:
        f.write(payload)

def main():
    root,prior,mirror=map(Path,sys.argv[1:])
    expected={"protocollo.json":"189c81558830fef860ed69339a1ee5abdc01811d2a0f5851a16c94abc351ea17",
              "riscontro.json":"95f2a8a67a125f194eb1d85b71973f23c5e9f25fb6fe96044409836983b0ac0b"}
    members={n:(root/n).read_bytes() for n in ("README.md","analizza.py","archivia.py","protocollo.json","riscontro.json","replay.json","UVIS.zip")}
    for n,digest in expected.items():
        raw=(prior/n).read_bytes()
        if sha(raw)!=digest:
            raise ValueError(f"Historical input differs: {n}")
        members[f"parent/{n}"]=raw
    p=json.loads(members["protocollo.json"])
    historical=json.loads(members["parent/protocollo.json"])
    for name,digest in historical["sha256"].items():
        raw=(prior/name).read_bytes()
        if sha(raw)!=digest:
            raise ValueError(f"Historical FITS differs: {name}")
        members[f"parent/{name}"]=raw
    if (members["riscontro.json"]!=members["replay.json"] or
            json.loads(members["riscontro.json"])["protocolSha256"]!=sha(members["protocollo.json"]) or
            p["officialSystemArchive"]!=sha(members["UVIS.zip"])):
        raise ValueError("Report or official archive differs")
    leaf="BKL046-WFC3-QE-peso-sistema-v1.zip"
    local=root/leaf
    mirror.mkdir(exist_ok=True)
    with ZipFile(local,"x",ZIP_DEFLATED) as archive:
        for n,raw in members.items():
            archive.writestr(n,raw)
    value=local.read_bytes()
    remote=mirror/leaf
    put(remote,value)
    for path in (local,remote):
        if sha(path.read_bytes())!=sha(value):
            raise ValueError("Archive copy differs")
        with ZipFile(path) as archive:
            if archive.namelist()!=list(members) or any(archive.read(n)!=data for n,data in members.items()):
                raise ValueError(f"Archive members differ: {path}")
    receipt=dict(archive=leaf,sha256=sha(value),verifiedCopies=2,members={n:sha(raw) for n,raw in members.items()})
    put(root/"custodia.json",(json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
    print(sha(value),len(members),flush=True)
if __name__=="__main__":
    main()
