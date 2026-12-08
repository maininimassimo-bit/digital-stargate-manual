"""Inject original process death at publication boundaries on isolated NTFS."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys
import tempfile
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
BASE = runpy.run_path(str(ROOT / "banco-seconda-ammissione.py"))
Actor, need = BASE["Actor"], BASE["require"]

PUBLISH = r'''
folder, scenario, module, pin = args
raw=Path(module).read_bytes()
assert sha256(raw).hexdigest()==pin
code={"__name__":"staged_publication_replica"}
exec(compile(raw,module,"exec"),code)
root=Path(folder).resolve(strict=True)
assert root.drive=="O:" and root.parent.name.startswith("DSG-custody-")
from fixture.release_custody import WindowsFiles
from io import BytesIO
from zipfile import ZipFile,ZipInfo
import os
files=WindowsFiles()
with files.directory(root) as directory:
    original=files.identity(directory)
archive=BytesIO()
with ZipFile(archive,"w") as out:
    out.writestr(ZipInfo("operation/probe-receipt.json"),b'{"witness":true}')
payload=archive.getvalue()
accounting=(json.dumps(dict(sha256=sha256(payload).hexdigest(),
                            byteLength=len(payload),scientificAcceptance=False))+"\n").encode()

def guard(stage):
    if stage==scenario:
        emit(dict(phase=stage))
        assert line()=={"continue":True}

def write(path,data):
    with path.open("xb") as file:
        assert file.write(data)==len(data)
        file.flush()
        os.fsync(file.fileno())

def read(path,root,*,limit):
    assert path.parent==root and not (path.lstat().st_file_attributes & 0x400)
    with path.open("rb") as file:
        data=file.read(limit+1)
    assert len(data)<=limit
    return data

publisher=code["ArchivePublication"](files=files,root=root,root_identity=original,operation="7"*32,
    write_exclusive=write,read_regular=read,guard=guard)
try:
    publisher.publish(payload,accounting)
except OSError as error:
    emit(dict(rejected=True,winError=error.winerror))
else:
    emit(dict(published=True))
'''

TARGET = "api-probe-" + "7"*32
STAGE = "."+TARGET+".pending"


def check_complete(folder):
    archive = (folder/"operation-prefinal.zip").read_bytes()
    record = json.loads((folder/"postexit-accounting.json").read_bytes())
    need(record == dict(sha256=sha256(archive).hexdigest(),byteLength=len(archive),scientificAcceptance=False),
         "Accounting does not prove the archive")
    with ZipFile(BytesIO(archive)) as zipped:
        need(zipped.namelist()==["operation/probe-receipt.json"] and
             zipped.read(zipped.namelist()[0])==b'{"witness":true}',"Wrong synthetic receipt")


def run(folder, mode):
    root=folder/"archive"
    root.mkdir()
    module=ROOT/"pubblica.py"
    if mode=="collision":
        target=root/TARGET
        target.mkdir()
        (target/"original.txt").write_bytes(b"untouched")
    actor=Actor(PUBLISH,str(root),mode,str(module),sha256(module.read_bytes()).hexdigest())
    try:
        message=actor.receive()
        if mode in {"verified-operation-prefinal.zip","before-rename","after-rename"}:
            need(message=={"phase":mode},"Wrong interruption point")
            need((root/TARGET).exists() is (mode=="after-rename"),"Unexpected permanent visibility at barrier")
            actor.process.kill()
            need(actor.process.wait(timeout=5)!=0,"Publisher did not stop")
        else:
            need(actor.process.wait(timeout=5)==0,"Publisher failed")
            if mode=="collision":
                need(message["rejected"] and message["winError"] in {80,183},"Target collision not refused")
            else:
                need(message=={"published":True},"Normal commit did not complete")
        if mode in {"valid","after-rename"}:
            check_complete(root/TARGET)
            need(not (root/STAGE).exists(),"Stage remained after rename")
            outcome="FINAL_COMPLETE"
        elif mode=="collision":
            need({p.name for p in (root/TARGET).iterdir()}=={"original.txt"} and
                 (root/TARGET/"original.txt").read_bytes()==b"untouched","Target overwritten")
            check_complete(root/STAGE)
            outcome="COLLISION_ORIGINAL_PRESERVED"
        else:
            need(not (root/TARGET).exists(),"Partial permanent object")
            if mode=="before-rename":
                check_complete(root/STAGE)
            else:
                need({p.name for p in (root/STAGE).iterdir()}=={"operation-prefinal.zip"},"Expected one staged file")
            outcome="STAGE_ONLY"
        return outcome
    finally:
        actor.cleanup()


def main():
    report,scratch=map(Path,sys.argv[1:])
    need(scratch.resolve().drive=="O:" and not report.exists(),"Use fresh O: scope")
    cases={}
    for mode in ("valid","verified-operation-prefinal.zip","before-rename","after-rename","collision"):
        with tempfile.TemporaryDirectory(prefix="DSG-custody-",dir=scratch) as root:
            cases[mode]=run(Path(root),mode)
    result=dict(schema="BKL046_R17_ARCHIVE_VISIBILITY_REPLICA_V1",cases=cases,
                publisherSha256=sha256((ROOT/"pubblica.py").read_bytes()).hexdigest(),
                formalReleaseNotPerformed=True,canonicalRegistryAccesses=0,
                nativeAdmissionRequested=False,pixInsightStarted=False)
    with report.open("x",encoding="utf-8") as file:
        json.dump(result,file,sort_keys=True,indent=2)
        file.write("\n")
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()
