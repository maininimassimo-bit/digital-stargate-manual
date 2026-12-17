from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
import tempfile
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
CANDIDATE = Path("O:/BKL051-M51-F06-candidata-operazione-20261204")
ARCHIVE = HERE.parent/"BKL051-F06-scadenza-testimone-Qt-M51-20261204"/"F06-M51-operazione-candidata.zip"
ARCHIVE_SHA = "284f0c871892e4be320ccd5b0ef90e1407d7ba30bbeeda6b22f6635849ea39d9"
CANONICAL = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state")


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def canonical():
    active=(CANONICAL/"active.json").read_bytes()
    reserve=json.loads(active)["reservation"]
    names=("active.json",f"{reserve}-acquired.json",f"{reserve}-original.json")
    return [digest((CANONICAL/name).read_bytes()) for name in names],(CANONICAL/f"{reserve}-released.json").exists()


def main():
    node,target=map(Path,sys.argv[1:])
    need(digest(ARCHIVE.read_bytes())==ARCHIVE_SHA,"F06_PINNED_PARENT_ARCHIVE")
    with ZipFile(ARCHIVE) as archive:
        names=archive.namelist()
        need(len(names)==len(set(names))==158,"F06_PINNED_PARENT_INVENTORY")
        for name in names:
            need(Path(name).as_posix()==name and not Path(name).is_absolute() and ".." not in name.split("/"),"F06_PINNED_PARENT_NAME")
            need((CANDIDATE/name).read_bytes()==archive.read(name),"F06_PINNED_PARENT_FILE")
    before=canonical()
    with tempfile.TemporaryDirectory(prefix="f06-parent-observer-",dir="O:/") as root:
        generated=Path(root)/"report.json"
        # Run the local fixture from O:. Node probes package.json ancestors on UNC paths.
        for name in ("collauda.cjs","padre.py"):
            (Path(root)/name).write_bytes((HERE/name).read_bytes())
        run=subprocess.run([node,Path(root)/"collauda.cjs",sys.executable,CANDIDATE,root,generated],
                           capture_output=True,timeout=95)
        need(run.returncode==0,run.stderr.decode(errors="replace"))
        result=json.loads(generated.read_bytes())
        need(len(result["cases"])==5 and not result["canonicalAdmission"] and result["nativeExecutions"]==0,
             "F06_PARENT_RESULT_SCOPE")
    need(canonical()==before,"F06_LIVE_REGISTRY_CHANGED")
    result.update(schema="BKL051_F06_M51_ORIGINAL_PARENT_BINDING_REPLICA_V1",archiveSha256=ARCHIVE_SHA,
                  subjectSha256=digest((CANDIDATE/"review-subject.json").read_bytes()),verifiedCandidateFiles=158,
                  canonicalRecordsByteIdentical=True,actualProcessHandles=True,handoffUsesOriginalFd4=True)
    with target.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(run.stdout.decode().strip())


if __name__=="__main__":
    main()