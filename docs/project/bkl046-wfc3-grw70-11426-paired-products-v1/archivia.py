from hashlib import file_digest, sha256
from pathlib import Path
from shutil import copyfileobj
import json
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

PARENT = "11a76f759037f121db4d677b34143754746f0925cf09b9a787766be8a17f7170"


def digest(path):
    with path.open("rb") as source:
        return file_digest(source,"sha256").hexdigest()


def main():
    root, parent, parent_mirror, mirror, runtime = map(Path,sys.argv[1:])
    if any(digest(path)!=PARENT for path in (parent,parent_mirror)):
        raise ValueError("Parent archive differs")
    names=("README.md","analizza.py","riscontro-incertezza.json","acquisizione.json","archivia.py","protocollo.json","riscontro.json","replay.json")
    members={n:(root/n).read_bytes() for n in names}
    for row in json.loads(members["acquisizione.json"])["products"].values():
        if row["status"]=="CAPTURED":
            name="source/"+row["flt"]
            content=(root/name).read_bytes()
            if sha256(content).hexdigest()!=row["sha256"]:
                raise ValueError("FLT archive input differs")
            members[name]=content
    if members["riscontro.json"]!=members["replay.json"]:
        raise ValueError("Replay differs")
    leaf=root.name+".zip"
    archive=root/leaf
    with ZipFile(archive,"x",ZIP_DEFLATED) as out:
        for key,raw in members.items():
            out.writestr(key,raw)
    mirror.mkdir()
    copy=mirror/leaf
    with archive.open("rb") as src, copy.open("xb") as dst:
        copyfileobj(src,dst)
    if digest(archive)!=digest(copy):
        raise ValueError("Archive copy differs")
    for path in (archive,copy):
        with ZipFile(path) as z:
            if z.namelist()!=list(members) or any(z.read(k)!=v for k,v in members.items()):
                raise ValueError("Members differ")
    with tempfile.TemporaryDirectory(prefix="GRW70-11426-parent-replay-",dir=root) as temp:
        base=Path(temp)
        package=base/"increment"
        inputs=base/"parent"
        with ZipFile(copy) as z:
            z.extractall(package)
        with ZipFile(parent_mirror) as z:
            z.extractall(inputs)
        result=package/"test.json"
        subprocess.run([sys.executable,"-I","-B","-S",str(package/"analizza.py"),str(package),str(inputs),str(runtime),str(result),"offline"],
                       check=True,capture_output=True)
        if result.read_bytes()!=members["riscontro.json"]:
            raise ValueError("Archived parent replay differs")
    receipt=dict(archive=leaf,sha256=digest(archive),copies=2,parents={"11426":PARENT},
                 replayFromMirrors=True,members={k:sha256(v).hexdigest() for k,v in members.items()})
    with (root/"custodia.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(receipt,out,indent=2,sort_keys=True)
        out.write("\n")
    print(json.dumps(dict(archiveSha256=receipt["sha256"],verifiedMembers=len(members),replayFromMirrors=True)))


if __name__=="__main__":
    main()






