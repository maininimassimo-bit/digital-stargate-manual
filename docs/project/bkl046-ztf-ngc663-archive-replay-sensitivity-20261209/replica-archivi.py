"""Replay the frozen NGC 663 measurement using only the two verified archives and runtime."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).parent
ARCHIVES = {
    "BKL046-ZTF-NGC663-Primi-Prodotti-20261209.zip":"fb213d76db2329228a756b5f8065ed8c512161f4408b0adbc75c2ecdeb9789d3",
    "BKL046-ZTF-NGC663-Prodotti-Alternativi-20261209.zip":"819e4dcf4810080751c250c2f194dd262c331af7233546396c84192d0fe2c48a",
    "BKL046-ZTF-NGC663-Prima-Terna-20261209.zip":"19bb37426eb10d5824a145ba480c8be39a7f55c3404421c3538e3f73a2fbb681",
    "BKL046-ZTF-NGC663-Controlli-Isolati-20261209.zip":"93fe93ec0f42c645f57f71e821a67e67eacecb73adeb139774240a199077af95",
    "BKL046-ZTF-NGC663-Quattro-Visite-20261209.zip":"f2b95f51478382f56e9b6934bc741b8d7be3a9fcc590bc70e0f516c460247ae1",
}
MANIFEST = "d6bb44f72c3f530bf522e790ce00fb17f7d5edffeef8ee28ebae86fdd414c40a"
EXPECT = "e27364281c8ad26420bba0f21db95b533d51fafe5c829c69855d02c88c65fa69"
INPUTS = ("coorte-r4.json","controlli.json","prodotti-completi.json","preflight-completo.json",
          "riscontro-quattro-log.json","fit-congiunto-stack.py","correzioni-donatori.json","misura-quattro-visite.py")


def digest(path):
    with path.open("rb") as reader:
        from hashlib import file_digest
        return file_digest(reader,"sha256").hexdigest()


def write(path, blob):
    with path.open("xb") as writer:
        writer.write(blob)


def main(h,k,runtime,output):
    for name,pin in ARCHIVES.items():
        if digest(h/name)!=pin or digest(k/name)!=pin:
            raise ValueError(f"Archive copy differs: {name}")
    home=ROOT.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="replica-fits-",dir=home) as tmp:
        target=Path(tmp).resolve(strict=True)
        if target.parent!=home or not target.name.startswith("replica-fits-"):
            raise ValueError("Unexpected scratch directory")
        top=next(reversed(ARCHIVES))
        with ZipFile(h/top) as final:
            for name in INPUTS:
                write(target/name,final.read(name))
        if digest(target/"prodotti-completi.json")!=MANIFEST:
            raise ValueError("Frozen product manifest differs")
        manifest=json.loads((target/"prodotti-completi.json").read_bytes())
        wanted = {}
        for record in manifest["products"]:
            picked=[a for a in record["attempts"] if a.get("file")]
            if len(picked)!=1:
                raise ValueError("Ambiguous FITS roster")
            leaf=picked[0]["file"]
            if Path(leaf).name!=leaf or leaf in wanted:
                raise ValueError("Unexpected FITS name")
            wanted[leaf]=picked[0]["sha256"]
        if len(wanted)!=12:
            raise ValueError("Expected 12 FITS members")
        matched={}
        for name in ARCHIVES:
            with ZipFile(h/name) as archive:
                for entry in archive.infolist():
                    if entry.filename not in wanted:
                        continue
                    content=archive.read(entry)
                    if sha256(content).hexdigest()!=wanted[entry.filename]:
                        raise ValueError(f"FITS member differs: {entry.filename}")
                    if entry.filename not in matched:
                        write(target/entry.filename,content)
                        matched[entry.filename]=dict(archive=name,sha256=wanted[entry.filename],bytes=len(content))
        if matched.keys()!=wanted.keys():
            raise ValueError("FITS reconciliation incomplete")
        result=target/"riscontro-replica.json"
        subprocess.run([sys.executable,"-I","-S","-B",str(target/"misura-quattro-visite.py"),str(runtime),
                        str(target/"fit-congiunto-stack.py"),str(target/"correzioni-donatori.json"),str(result)],
                       check=True,timeout=60)
        if digest(result)!=EXPECT:
            raise ValueError("Archive replay differs")
    state=dict(schema="BKL046_ZTF_NGC663_DUAL_ARCHIVE_REPLAY_V1",archivePairs=ARCHIVES,fits=matched,
               reportSha256=EXPECT,usedWorkingFits=False,fitsCount=len(matched),nativeExecutions=0)
    write(output,(json.dumps(state,indent=2,sort_keys=True)+"\n").encode())


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
