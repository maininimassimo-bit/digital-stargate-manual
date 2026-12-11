from hashlib import sha256,file_digest
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED,ZipFile

PINS={
    "BKL046-WFC3-SN2002HH-Gaia-v1.zip":"5d03410ee7a5396c3f37fa2c8fb9dae86dc74297380bc248b14bc6c5e788c501",
    "BKL046-WFC3-terne-associazioni-v1.zip":"0a6d7d1b3f0ebea235846fd307459ecc1814a11c3e9a584a2ebfca0a1a540370",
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
    for item in ("acquisisci-fits.py","acquisisci-gaia.py","gaia.adql","gaia.csv","gaia-custodia.json","acquisizione.json","custodisci-fits.py","custodia-fits.json","dq-gaia.py","dq-SN2002HH.json","dq-SN2002HH-replay.json","dq-SN2004ET.json","dq-SN2004ET-replay.json"):
        members[item]=(root/item).read_bytes()
    record=json.loads(members["gaia-custodia.json"])
    if record["responseSha256"]!=sha(members["gaia.csv"]) or record["querySha256"]!=sha(members["gaia.adql"]):
        raise ValueError("Gaia custody fingerprints differ")
    for name in ("dq-SN2002HH","dq-SN2004ET"):
        if members[name+".json"]!=members[name+"-replay.json"]:
            raise ValueError(f"DQ replay differs: {name}")
    receipt=json.loads(members["custodia-fits.json"])
    if receipt["acquisitionSha256"]!=sha(members["acquisizione.json"]):
        raise ValueError("FITS custody fingerprint differs")
    if members["riscontro.json"]!=members["replay.json"]:
        raise ValueError("Reported replay differs")
    if json.loads(members["riscontro.json"])["protocolSha256"]!=sha(members["protocollo.json"]):
        raise ValueError("Protocol binding differs")
    name="BKL046-WFC3-SN2004ET-Gaia-v1.zip"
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

