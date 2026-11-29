from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED,ZipFile

def digest(raw):
    return sha256(raw).hexdigest()
def write(path,value):
    with path.open("xb") as f:
        f.write(value)

def main():
    root,mirror,cal,field,empirical,pair=map(Path,sys.argv[1:])
    files={n:(root/n).read_bytes() for n in (
        "README.md","protocollo.json","WFC3-ISR-2026-02.pdf","confronta.py","riscontro.json","replay.json","archivia.py")}
    if files["riscontro.json"]!=files["replay.json"]:
        raise ValueError("Calibration replay differs")
    plan=json.loads(files["protocollo.json"])
    if digest(files["WFC3-ISR-2026-02.pdf"])!=plan["source"]["sha256"]:
        raise ValueError("STScI report changed")
    for name,path in dict(standard=cal/"riscontro.json",field=field,empirical=empirical,paired=pair,
                         csv1=cal/"wfc3uvis1_aper_007_syn.csv",csv2=cal/"wfc3uvis2_aper_007_syn.csv").items():
        raw=path.read_bytes()
        if digest(raw)!=plan["pins"][name]:
            raise ValueError(f"Study input changed: {name}")
        files[f"input/{name}-{path.name}"]=raw
    archive=root/"BKL046-WFC3-EE-2026-v1.zip"
    mirror.mkdir(exist_ok=True)
    companion=mirror/archive.name
    with ZipFile(archive,"x",compression=ZIP_DEFLATED) as z:
        for n,value in files.items():
            z.writestr(n,value)
    raw=archive.read_bytes()
    write(companion,raw)
    for path in (archive,companion):
        if path.read_bytes()!=raw:
            raise ValueError("Archive copy differs")
        with ZipFile(path) as z:
            if z.namelist()!=list(files) or any(z.read(n)!=b for n,b in files.items()):
                raise ValueError("Archive contents differ")
    receipt=dict(archive=archive.name,archiveSha256=digest(raw),verifiedCopies=2,
                 members={n:digest(value) for n,value in files.items()})
    write(root/"custodia.json",(json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
    print(digest(raw),len(files))

if __name__=="__main__":
    main()

