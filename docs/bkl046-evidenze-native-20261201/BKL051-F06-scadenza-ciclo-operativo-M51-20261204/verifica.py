from hashlib import sha256
from pathlib import Path
import json
import runpy
import subprocess
import sys
import tempfile
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
OLD = Path("O:/BKL051-M51-F06-candidata-revisione-20261204/F06-M51-candidata-revisione.zip")
NEW = HERE.parent/"BKL051-F06-gate-console-scadenza-M51-20261204"/"F06-M51-console-scadenza-candidata.zip"
PINS = {
    "historical": ("2459a406a913812e5a1c5857fbf831f80e5275eaf725022cc8bc009b5bd44b87",
                   "713f174ba03cd23ba82a781fb5043845bf4509137a5740e3f24865fe862f8b9b"),
    "corrected": ("1da850cbe0255a162ae3ab73e924e441eec199629877ce882a7567c7f51a13d6",
                  "158581e216ca82aaaddc44de75d31686de40ea1f9d4909b6c53003e85bbd9539"),
}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def stage(root,zipped,pin):
    zip_pin, subject_pin = pin
    need(digest(zipped.read_bytes())==zip_pin,"F06_PINNED_ARCHIVE")
    root.mkdir()
    with ZipFile(zipped) as archive:
        names=archive.namelist()
        need(len(names)==len(set(names)),"F06_DUPLICATE_MEMBER")
        subject=archive.read("review-subject.json")
        need(digest(subject)==subject_pin,"F06_PINNED_SUBJECT")
        modules=json.loads(subject)["launcherMembersSha256"]
        need(len(modules)==24,"F06_MODULE_COUNT")
        for name,value in modules.items():
            need(name==Path(name).name and all(c not in name for c in ":/\\"),"F06_MEMBER_NAME")
            data=archive.read("launcher/"+name)
            need(digest(data)==value,"F06_LAUNCHER_MODULE_PIN")
            with (root/name).open("xb") as file:
                file.write(data)
    return modules


def main():
    node,target=map(Path,sys.argv[1:])
    with tempfile.TemporaryDirectory(prefix="f06-console-lifecycle-",dir="O:/") as work:
        root=Path(work)
        old,new=root/"old",root/"new"
        pins_old=stage(old,OLD,PINS["historical"])
        pins_new=stage(new,NEW,PINS["corrected"])
        need([name for name in pins_old if pins_old[name]!=pins_new[name]]==["console-review-gate.cjs"],
             "F06_NON_GATE_MODULE_CHANGED")
        trial=root/"receipt.json"
        run=subprocess.run([node,HERE/"collauda.cjs",new,old,trial],capture_output=True,timeout=25)
        need(run.returncode==0,run.stderr.decode(errors="replace"))
        before=json.loads(trial.read_bytes())
        need(all(digest((folder/name).read_bytes())==value for folder,pins in ((old,pins_old),(new,pins_new))
                 for name,value in pins.items()),"F06_TEST_MODULE_MUTATED")
    report=dict(schema="BKL051_F06_CONSOLE_DEADLINE_LIFECYCLE_FIXTURE_V1",
                archivePins={key:dict(archiveSha256=value[0],subjectSha256=value[1]) for key,value in PINS.items()},
                replay=before)
    with target.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    print(run.stdout.decode().strip())


if __name__=="__main__":
    main()