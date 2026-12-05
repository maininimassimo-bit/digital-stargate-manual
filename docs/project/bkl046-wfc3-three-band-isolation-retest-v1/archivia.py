from hashlib import file_digest
import json
from pathlib import Path
from shutil import copyfileobj
import sys
from zipfile import ZIP_STORED,ZipFile

PINS=(
    "e179020a357d8e6dfc799c9694a83e54ad6fd067fca445517e742abcce15e9f5",
    "6840a83f4642f37ffe2891e39f16c81a247d4171c9ef828aa77687c62e5e79ba",
    "4404d50a999f7d7c2e0e18c9496cacee734267d4b6e88dce7434abde4b270cbe",
)
NAMES=("README.md","acquisisci.py","analizza.py","archivia.py","protocollo.json",
       "acquisizione.json","riscontro.json","replay.json","gaia-controlla.py","gaia-riscontro.json","centro-controlla.py","centro-riscontro.json")

def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def main():
    root,mirror,*input_paths=map(Path,sys.argv[1:])
    hashes={name:digest(root/name) for name in NAMES}
    if hashes["riscontro.json"]!=hashes["replay.json"]:
        raise ValueError("Replay differs")
    if tuple(digest(path) for path in input_paths)!=PINS:
        raise ValueError("Base input archive differs from published SHA-256")
    capture=json.loads((root/"acquisizione.json").read_bytes())
    if capture["protocolSha256"]!=hashes["protocollo.json"]:
        raise ValueError("Archive acquisition protocol differs")
    for r in capture["records"]:
        member=f"source/{r['observation']}_flc.fits"
        if digest(root/member)!=r["sha256"] or (root/member).stat().st_size!=r["bytes"]:
            raise ValueError(f"Repeat exposure differs: {member}")
        hashes[member]=r["sha256"]
    archive_name="BKL046-WFC3-ritest-tre-bande-v1.zip"
    local=root/archive_name
    remote=mirror/archive_name
    mirror.mkdir(exist_ok=True)
    with ZipFile(local,"x",compression=ZIP_STORED) as z:
        for name in hashes:
            z.write(root/name,name)
    with ZipFile(local) as z:
        if tuple(z.namelist())!=tuple(hashes):
            raise ValueError("Archive inventory differs")
        for name, pin in hashes.items():
            with z.open(name) as member:
                if file_digest(member,"sha256").hexdigest()!=pin:
                    raise ValueError(f"Archive member altered: {name}")
    with local.open("rb") as source,remote.open("xb") as destination:
        copyfileobj(source,destination,1024*1024)
    pin=digest(local)
    if digest(remote)!=pin:
        raise ValueError("H copy differs")
    with (root/"custodia.json").open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(archive=archive_name,archiveSha256=pin,archiveBytes=local.stat().st_size,
                       requiredInputSha256=dict(zip((p.name for p in input_paths),PINS,strict=True)),members=hashes,verifiedCopies=2),
                  f,indent=2,sort_keys=True)
        f.write("\n")
    print(json.dumps(dict(archiveSha256=pin,archiveMembers=len(hashes))))

if __name__=="__main__":
    main()

