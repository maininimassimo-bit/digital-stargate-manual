from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import secrets
import subprocess
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

NAME="BKL046-IGAPS-collaudo-integrato-v5.zip"
SUBJECT="ff8a63aeb1363403da081148e3ce621e354df7f075cbf2b83f011483cb357678"
CANDIDATE="3b014f6630881cd32b7670f82edb0cd7f75e694cd375a0a3130613179a1ea7a3"
ROOT=Path("O:/")

def digest(raw):
    return sha256(raw).hexdigest()

def replay(raw,node,python):
    with ZipFile(BytesIO(raw)) as outer:
        package=outer.read("candidata.zip")
        assert digest(package)==CANDIDATE
        base=ROOT/("BKL046-IGAPS-replay-v5-"+secrets.token_hex(12))
        base.mkdir()
        candidate=base/"candidata"
        candidate.mkdir()
        with ZipFile(BytesIO(package)) as z:
            assert digest(z.read("launcher-subject.json"))==SUBJECT
            for leaf in z.namelist():
                assert Path(leaf).name==leaf
                (candidate/leaf).write_bytes(z.read(leaf))
        for leaf in ("prova-integrazione.cjs","prova-padre.py","testimone-avvio.ps1"):
            (candidate/leaf).write_bytes(outer.read(leaf))
        for leaf in ("guard_replica.py","leggi-replica.py"):
            (base/leaf).write_bytes(outer.read(leaf))
        lab=base/"prova"
        lab.mkdir()
        kit=ROOT/"BKL046-IGAPS-fascicolo-bilineare-nativo-v1"
        actual=digest((kit/"manifest-scienza.json").read_bytes())
        assert actual=="cbe45bac1b7f69364899eb2ac45175e352e36ad09b0b57c2c92c030cf4e9efd9"
        result=subprocess.run([str(node),str(candidate/"prova-integrazione.cjs"),SUBJECT,str(python),
                               str(base),str(lab),str(kit)],capture_output=True,timeout=45)
        if result.returncode:
            raise ValueError(result.stderr.decode(errors="replace"))
        expected=json.loads(outer.read("riscontro.json"))
        assert json.loads(result.stdout)==expected
        return expected

def main(candidate,mirror,node,python):
    base=Path(__file__).resolve().parent
    files={"candidata.zip":candidate.read_bytes()}
    for leaf in ("README.md","riscontro.json","guard_replica.py","leggi-replica.py","archivia.py"):
        files[leaf]=(base/leaf).read_bytes()
    for leaf in ("prova-integrazione.cjs","prova-padre.py","testimone-avvio.ps1"):
        files[leaf]=(base/"candidata"/leaf).read_bytes()
    with ZipFile(base/NAME,"x") as z:
        for leaf,raw in sorted(files.items()):
            z.writestr(ZipInfo(leaf),raw,compress_type=ZIP_DEFLATED,compresslevel=9)
    raw=(base/NAME).read_bytes()
    report=replay(raw,node,python)
    with (mirror/NAME).open("xb") as stream:
        stream.write(raw)
    assert (mirror/NAME).read_bytes()==raw
    print(json.dumps(dict(archiveSha256=digest(raw),candidateSha256=CANDIDATE,replayed=report)))

if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
