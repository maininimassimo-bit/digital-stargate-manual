from hashlib import file_digest
import json
from pathlib import Path
from shutil import copyfileobj
import sys
from zipfile import ZipFile, ZIP_DEFLATED

def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()

def main():
    root, dest = map(Path,sys.argv[1:])
    report=(root/"riscontro.json").read_bytes()
    if (root/"replay.json").read_bytes()!=report:
        raise ValueError("Census replay differs")
    names={n:digest(root/n) for n in ("README.md","censimento-annuale.py","seleziona.py","archivia.py","riscontro.json","replay.json")}
    for entries in json.loads(report)["pages"].values():
        for entry in entries:
            for name, expected in entry["fingerprints"].items():
                member=f"annuali/{name}"
                if digest(root/member)!=expected or member in names:
                    raise ValueError(f"Annual page differs: {member}")
                names[member]=expected
    local=root/"BKL046-WFC3-censimento-archivio-v1.zip"
    mirror=dest/local.name
    dest.mkdir(exist_ok=True)
    with ZipFile(local,"x",compression=ZIP_DEFLATED) as output:
        for name in names:
            output.write(root/name,name)
    with ZipFile(local) as archive:
        if len(archive.namelist())!=len(names) or set(archive.namelist())!=set(names):
            raise ValueError("Census archive inventory differs")
        for name, expected in names.items():
            with archive.open(name) as member:
                if file_digest(member,"sha256").hexdigest()!=expected:
                    raise ValueError(f"Archived page differs: {name}")
    with local.open("rb") as source, mirror.open("xb") as output:
        copyfileobj(source,output,1024*1024)
    fp=digest(local)
    if digest(mirror)!=fp:
        raise ValueError("H archive differs")
    with (root/"custodia.json").open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(archive=local.name,archiveBytes=local.stat().st_size,archiveSha256=fp,members=names,verifiedCopies=2),
                  f,sort_keys=True,indent=2)
        f.write("\n")
    print(json.dumps(dict(members=len(names),sha256=fp)))

if __name__=="__main__":
    main()

