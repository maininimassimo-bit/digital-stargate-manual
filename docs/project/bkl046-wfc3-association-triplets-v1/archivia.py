from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile
from hashlib import sha256,file_digest
import json, sys

def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()

def write(path,content):
    with path.open("xb") as stream:
        stream.write(content)

def main():
    root,mirror,parent,catalog=map(Path,sys.argv[1:])
    verified={
        parent.name:"b27131a7491bee9facf00f11e6459d72481f635608074b6941e37b5ca70acfe6",
        catalog.name:"61763f1847e029ab2349f36cb457b5fe874f52108ba00c4b759e935bc221ff9d",
    }
    for path in (parent,catalog):
        if digest(path)!=verified[path.name]:
            raise ValueError(f"Parent archive differs: {path.name}")
    members={}
    for name in ("README.md","analizza.py","protocollo.json","preselezione.json","prodotti.py","prodotti.json",
                 "prodotti-replay.json","intestazioni.py","intestazioni.json","intestazioni-replay.json","archivia.py",
                 "riepilogo.json","acquisisci.py","acquisizione.json","acquisizione-replay.json"):
        members[name]=(root/name).read_bytes()
    groups=json.loads(members["prodotti.json"])
    headers=json.loads(members["intestazioni.json"])
    if groups["preselectionSha256"]!=sha256(members["preselezione.json"]).hexdigest() or (
            headers["productReport"]!=sha256(members["prodotti.json"]).hexdigest()):
        raise ValueError("Report basis differs")
    for name in ("prodotti","intestazioni","acquisizione"):
        if members[name+".json"]!=members[name+"-replay.json"]:
            raise ValueError(f"Offline replay differs: {name}")
    for name,pin in sorted(groups["captures"].items()):
        n=f"risposte/{name}"
        members[n]=(root/n).read_bytes()
        if sha256(members[n]).hexdigest()!=pin:
            raise ValueError(f"Captured response differs: {n}")
    for obs,row in sorted(headers["records"].items()):
        ext=".bin" if row["status"]==206 else ".missing.json"
        n=f"headers/{obs}{ext}"
        members[n]=(root/n).read_bytes()
        if sha256(members[n]).hexdigest()!=row["sha256"]:
            raise ValueError(f"Captured header differs: {n}")
    capture=json.loads(members["acquisizione.json"])
    for row in capture["records"]:
        n="m15/"+row["file"]
        members[n]=(root/n).read_bytes()
        if len(members[n])!=row["bytes"] or sha256(members[n]).hexdigest()!=row["sha256"]:
            raise ValueError(f"Captured M15 FITS differs: {n}")
    name="BKL046-WFC3-terne-associazioni-v1.zip"
    local=root/name
    mirror.mkdir(exist_ok=True)
    with ZipFile(local,"x",ZIP_DEFLATED) as archive:
        for member,raw in members.items():
            archive.writestr(member,raw)
    remote=mirror/name
    write(remote,local.read_bytes())
    sha=digest(local)
    if digest(remote)!=sha:
        raise ValueError("Archive copies differ")
    for path in (local,remote):
        with ZipFile(path) as archive:
            if archive.namelist()!=list(members) or any(archive.read(n)!=d for n,d in members.items()):
                raise ValueError(f"Archive contents differ: {path}")
    receipt=dict(archive=name,sha256=sha,verifiedCopies=2,verifiedParents=verified,
                 members=len(members),headerCaptures=len(headers["records"]),queryCaptures=len(groups["captures"]))
    write(root/"custodia.json",(json.dumps(receipt,indent=2,sort_keys=True)+"\n").encode())
    print(json.dumps(receipt,sort_keys=True),flush=True)

if __name__=="__main__":
    main()
