from hashlib import file_digest
import json
from pathlib import Path
from shutil import copyfileobj
import sys
from zipfile import ZIP_DEFLATED, ZipFile

NAMES = (
    "README.md","protocollo.json","prepara.py","riconcilia.py","custodia.py","verifica-ingressi.py",
    "riscontro.json","replay.json","input-archivi.json",
    "stephan-originale.py","stephan-diagnosi.py","stephan-congelato.json","stephan-strict.json","stephan-pure_cosmic.json",
    "ammassi-originale.py","ammassi-diagnosi.py","ammassi-congelato.json","ammassi-strict.json","ammassi-pure_cosmic.json",
)

def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def main():
    root, mirror = map(Path,sys.argv[1:])
    hashes={name:digest(root/name) for name in NAMES}
    if hashes["riscontro.json"]!=hashes["replay.json"]:
        raise ValueError("Reconciliation replay differs")
    mirror.mkdir(exist_ok=True)
    local=root/"BKL046-WFC3-DQ-isolamento-v1.zip"
    destination=mirror/local.name
    with ZipFile(local,"x",compression=ZIP_DEFLATED) as archive:
        for name in NAMES:
            archive.write(root/name,name)
    with ZipFile(local) as archive:
        if tuple(archive.namelist())!=NAMES:
            raise ValueError("Archive member set or ordering differs")
        for name, expected in hashes.items():
            with archive.open(name) as member:
                if file_digest(member,"sha256").hexdigest()!=expected:
                    raise ValueError(f"Archived bytes differ: {name}")
    with local.open("rb") as source,destination.open("xb") as output:
        copyfileobj(source,output,1024*1024)
    fp=digest(local)
    if digest(destination)!=fp:
        raise ValueError("Physical H copy differs")
    with (root/"custodia.json").open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(archive=local.name,archiveSha256=fp,archiveBytes=local.stat().st_size,members=hashes,verifiedCopies=2),
                  f,indent=2,sort_keys=True)
        f.write("\n")
    print(json.dumps(dict(archiveSha256=fp,members=len(hashes))))

if __name__=="__main__":
    main()

