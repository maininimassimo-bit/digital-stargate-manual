from hashlib import sha256,file_digest
import json
from pathlib import Path
import sys
from zipfile import ZipFile,ZIP_DEFLATED

QUERIES=("47tuc","stephan","stephan-upper","documented-id","exact-minimum","example","caom-controllo")
PINS={
  "BKL046-WFC3-Stephan-v1.zip":"e179020a357d8e6dfc799c9694a83e54ad6fd067fca445517e742abcce15e9f5",
  "BKL046-WFC3-pose-ripetute-v1.zip":"6840a83f4642f37ffe2891e39f16c81a247d4171c9ef828aa77687c62e5e79ba",
  "BKL046-WFC3-ritest-tre-bande-v1.zip":"aaab296ea98fdf27cd651837ebc65dd7315955bfed8241eecc84a5da7cef5e95",
  "BKL046-WFC3-EE-2026-v1.zip":"78a4c5a9e32be90253c517f187335e66022abc036411c22a61df859860b5cd7f",
}
def sha(b):
    return sha256(b).hexdigest()
def encode(x):
    return (json.dumps(x,indent=2,sort_keys=True)+"\n").encode()
def write(path,b):
    with path.open("xb") as f:
        f.write(b)

def main():
    root,mirror,*parents=map(Path,sys.argv[1:])
    report=(root/"riscontro.json").read_bytes()
    if report!=(root/"replay.json").read_bytes():
        raise ValueError("Gaia replay differs")
    if {p.name for p in parents}!=set(PINS):
        raise ValueError("Archive dependencies differ")
    dependency={}
    for path in parents:
        with path.open("rb") as file:
            actual=file_digest(file,"sha256").hexdigest()
        if actual!=PINS[path.name]:
            raise ValueError(f"Archive changed: {path.name}")
        dependency[path.name]=dict(bytes=path.stat().st_size,sha256=actual)
    write(root/"ingressi.json",encode(dependency))
    members={n:(root/n).read_bytes() for n in (
        "README.md","gaia-misura.py","protocollo.json","riscontro.json","replay.json",
        "correzioni.py","correzioni.json","archivia.py","ingressi.json",
        "sonda.py","sonda-funzione.py","caom-controlla.py")}
    for name in QUERIES:
        for suffix in (".json","-query.json"):
            members[name+suffix]=(root/(name+suffix)).read_bytes()
        result=json.loads(members[name+".json"])
        expected="COMPLETE" if name=="caom-controllo" else "ERROR"
        if result["status"]!=expected:
            raise ValueError(f"Service control status differs: {name}")
    archive=root/"BKL046-WFC3-PSF-MAST-v1.zip"
    mirror.mkdir(exist_ok=True)
    remote=mirror/archive.name
    with ZipFile(archive,"x",ZIP_DEFLATED) as z:
        for n,b in members.items():
            z.writestr(n,b)
    raw=archive.read_bytes()
    write(remote,raw)
    for path in (archive,remote):
        if path.read_bytes()!=raw:
            raise ValueError("Archive copy differs")
        with ZipFile(path) as z:
            if z.namelist()!=list(members) or any(z.read(n)!=b for n,b in members.items()):
                raise ValueError("Archive contents differ")
    write(root/"custodia.json",encode(dict(archive=archive.name,archiveSha256=sha(raw),verifiedCopies=2,
                                              members={n:sha(b) for n,b in members.items()})))
    print(sha(raw),len(members))

if __name__=="__main__":
    main()

