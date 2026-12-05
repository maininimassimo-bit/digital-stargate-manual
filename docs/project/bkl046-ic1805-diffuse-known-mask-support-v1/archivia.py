from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile


def main():
    base,previous,mirror,vc=map(Path,sys.argv[1:])
    leaf=base.name+".zip"
    names=("README.md","analizza.py","setup-inversione.py","archivia.py","protocollo.json","riscontro.json")
    members={name:(base/name).read_bytes() for name in names}
    local=base/leaf
    with ZipFile(local,"x",ZIP_DEFLATED) as archive:
        for name,data in members.items():
            archive.writestr(name,data)
    mirror.mkdir()
    remote=mirror/leaf
    raw=local.read_bytes()
    with remote.open("xb") as out:
        out.write(raw)
    if raw!=remote.read_bytes():
        raise ValueError("Archive copy differs")
    for path in (local,remote):
        with ZipFile(path) as archive:
            if archive.namelist()!=list(members) or any(archive.read(k)!=v for k,v in members.items()):
                raise ValueError("Archive members differ")
    with tempfile.TemporaryDirectory(prefix="bkl046-ic1805-replay-",dir=base) as temp:
        root=Path(temp)
        with ZipFile(remote) as archive:
            archive.extractall(root)
        out=root/"replay.json"
        subprocess.run([sys.executable,"-I","-B","-S",str(root/"analizza.py"),str(root),str(previous),str(root/"setup-inversione.py"),str(vc),str(out)],
                       check=True,capture_output=True)
        if out.read_bytes()!=members["riscontro.json"]:
            raise ValueError("Archive-only script replay differs")
    receipt=dict(archive=leaf,sha256=sha256(raw).hexdigest(),copies=2,replayFromArchiveWithPinnedInputs=True,
                 members={k:sha256(v).hexdigest() for k,v in members.items()})
    with (base/"custodia.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(receipt,out,indent=2,sort_keys=True)
        out.write("\n")
    print(receipt["sha256"],flush=True)


if __name__=="__main__":
    main()


