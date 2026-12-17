from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile,ZIP_DEFLATED

PINS={
 "BKL046-WFC3-EE-ammassi-v1.zip":"e53e4b2c715f81eaf5a865f6ae9e263461ab610cd3c554efad2d3949ce2e6847",
 "BKL046-WFC3-seconda-acquisizione-v1.zip":"c664e4c08282451fe93fdac1fbbc3dbf60b5faa3c9c991bdb8eb341f15254fba",
}

def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()
def digest(raw):
    return sha256(raw).hexdigest()
def save(path,data):
    with path.open("xb") as f:
        f.write(data)
def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()

def main():
    root,mirror,*inputs=map(Path,sys.argv[1:])
    if len(inputs)!=4:
        raise ValueError("Expected two verified copies of each input archive")
    verified={}
    for path in inputs:
        fp=sha(path)
        if PINS[path.name]!=fp:
            raise ValueError(f"Input archive changed: {path.name}")
        verified.setdefault(path.name,[]).append(dict(sha256=fp,bytes=path.stat().st_size))
    if set(verified)!=set(PINS) or any(len(v)!=2 or v[0]!=v[1] for v in verified.values()):
        raise ValueError("Input copies differ")
    save(root/"ingressi.json",encode(verified))
    files={n:(root/n).read_bytes() for n in ("README.md","protocollo.json","analizza.py","archivia.py","ingressi.json",
                                              "riscontro.json","replay.json")}
    if files["riscontro.json"]!=files["replay.json"]:
        raise ValueError("Replay differs")
    report=json.loads(files["riscontro.json"])
    if report["protocolSha256"]!=digest(files["protocollo.json"]) or report["measurementSha256"]!=digest(files["analizza.py"]):
        raise ValueError("Measurement provenance differs")
    name="BKL046-WFC3-47Tuc-breve-lunga-v1.zip"
    archive=root/name
    mirror.mkdir(exist_ok=True)
    with ZipFile(archive,"x",ZIP_DEFLATED) as z:
        for n,data in files.items():
            z.writestr(n,data)
    raw=archive.read_bytes()
    save(mirror/name,raw)
    for p in (archive,mirror/name):
        if p.read_bytes()!=raw:
            raise ValueError("Archive copy differs")
        with ZipFile(p) as z:
            if z.namelist()!=list(files) or any(z.read(n)!=v for n,v in files.items()):
                raise ValueError("Archive contents differ")
    save(root/"custodia.json",encode(dict(archive=name,archiveSha256=digest(raw),copiesVerified=2,
                                            members={n:digest(b) for n,b in files.items()})))
    print(digest(raw))
if __name__=="__main__":
    main()

