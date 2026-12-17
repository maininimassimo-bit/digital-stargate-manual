from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys
import tempfile
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
REPLAY = HERE.parent / "BKL051-F06-regressione-candidata-M51-20261204" / "verifica.py"
REPLAY_SHA = "937e455e7c0653542603b21ee52768cc4a5ee25e15b538fde36eb4a0fe019138"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def main():
    node,report=map(Path,sys.argv[1:])
    need(sha256(REPLAY.read_bytes()).hexdigest()==REPLAY_SHA,"F06_REPLAY_FIXTURE_SOURCE")
    old=runpy.run_path(str(REPLAY))
    candidate=json.loads((HERE/"riscontro-candidata.json").read_bytes())
    source=HERE/"F06-M51-console-scadenza-candidata.zip"
    need(old["digest_path"](source)==candidate["archiveSha256"],"F06_REBOUND_ARCHIVE")
    with ZipFile(source) as archive,tempfile.TemporaryDirectory(prefix="f06-console-regression-",dir="O:/") as scratch:
        raw=archive.read("review-subject.json")
        need(sha256(raw).hexdigest()==candidate["subjectSha256"],"F06_REBOUND_SUBJECT")
        scope=json.loads(raw)
        members=scope["launcherMembersSha256"]
        need(len(members)==24,"F06_REBOUND_MODULE_COUNT")
        work=Path(scratch)/"launcher"
        work.mkdir()
        for name,pin in members.items():
            (work/name).write_bytes(old["verified_module"](archive,name,pin))
        execute=old["run_tests"]
        execute.__globals__["HERE"]=Path(scratch)
        cases=execute(node,Path(sys.executable),work)
        need(all(old["digest_path"](work/name)==pin for name,pin in members.items()),"F06_REBOUND_MODULE_CHANGED")
    data=dict(schema="BKL051_F06_CONSOLE_DEADLINE_REBOUND_REGRESSIONS_V1",archiveSha256=candidate["archiveSha256"],
              subjectSha256=candidate["subjectSha256"],cases=cases,passed=sum(c["count"] for c in cases),
              canonicalAdmission=False,nativeTrialsStarted=False)
    with report.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(data,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(data["passed"])


if __name__=="__main__":
    main()