from hashlib import sha256,file_digest
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED,ZipFile

PINS={
    "BKL046-WFC3-Stephan-v1.zip":"e179020a357d8e6dfc799c9694a83e54ad6fd067fca445517e742abcce15e9f5",
    "BKL046-WFC3-pose-ripetute-v1.zip":"6840a83f4642f37ffe2891e39f16c81a247d4171c9ef828aa77687c62e5e79ba",
    "BKL046-WFC3-ritest-tre-bande-v1.zip":"aaab296ea98fdf27cd651837ebc65dd7315955bfed8241eecc84a5da7cef5e95",
    "BKL046-WFC3-PSF-MAST-v1.zip":"b7d545db7cf8582e43f543cb496dc2f9ac2a7b2c5ba2af8b7bd051cd9edfe30a",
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
    members={n:(root/n).read_bytes() for n in ("README.md","protocollo.json","misura.py","ingressi.json",
                                             "archivia.py","riscontro.json","replay.json")}
    if members["riscontro.json"]!=members["replay.json"]:
        raise ValueError("Reported replay differs")
    if json.loads(members["riscontro.json"])["protocolSha256"]!=sha(members["protocollo.json"]):
        raise ValueError("Protocol provenance differs")
    name="BKL046-WFC3-Gaia-ripetibilita-colore-v1.zip"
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

