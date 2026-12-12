from ast import Assign, literal_eval, parse
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
import tempfile
from zipfile import ZipFile


HERE=Path(__file__).resolve().parent
BASE=Path("O:/BKL051-M51-F06-candidata-operazione-20261204")
FINAL=Path("O:/BKL051-M51-F06-candidata-ingresso-operativo-20261204")
ARCHIVE=HERE/"F06-M51-ingresso-operativo-candidata.zip"
PIN="a3f6b0c813c96619eb12f9b1ac4ede6dcb7fada9d5e2f26f0b7e893bb09eb17a"


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok,message):
    if not ok:
        raise ValueError(message)


def main():
    node,target=map(Path,sys.argv[1:])
    need(digest(ARCHIVE.read_bytes())==PIN,"SEALED_ARCHIVE_PIN")
    with ZipFile(ARCHIVE) as archive:
        need(len(archive.namelist())==len(set(archive.namelist()))==158,"SEALED_ARCHIVE_MEMBERS")
        for name in archive.namelist():
            need((FINAL/name).read_bytes()==archive.read(name),"SEALED_ARCHIVE_READBACK")
    src=(FINAL/"package/bootstrap.py").read_bytes()
    entries=[literal_eval(n.value) for n in parse(src).body if isinstance(n,Assign)
             and [t.id for t in n.targets if hasattr(t,"id")]==["ENTRY"]]
    need(len(entries)==1,"SEALED_BOOTSTRAP_ENTRY")
    with tempfile.TemporaryDirectory(prefix="f06-sealed-loader-",dir="O:/") as scratch:
        temp=Path(scratch)
        script=temp/"collauda.cjs"
        script.write_bytes((HERE/script.name).read_bytes())
        loader=temp/"bootstrap-entry.py"
        loader.write_bytes(entries[0].encode("ascii"))
        report=temp/"test.json"
        run=subprocess.run([node,script,BASE,FINAL,loader,report],capture_output=True,timeout=25)
        need(run.returncode==0,run.stderr.decode(errors="replace"))
        raw=report.read_bytes()
    parsed=json.loads(raw)
    parsed["candidateArchiveSha256"]=PIN
    parsed["archiveFilesVerified"]=158
    with target.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(parsed,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(run.stdout.decode().strip())


if __name__=="__main__":
    main()