import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE=Path(__file__).parent
CANDIDATE=HERE.parent/"BKL046-MARS-v12-attestazione-SCM-candidata-20261204/candidata"
INSTALL=Path("C:/Program Files/DSG-MARS-PJSR-1719-Control")
REGISTRY=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state")
ARCHIVE=HERE.parent/"BKL046-MARS-riscontro-reale-v493"
SCRIPT=HERE/"scambia.py"
SWAP=runpy.run_path(str(SCRIPT))
digest=SWAP["digest"]
encode=SWAP["encode"]
need=SWAP["need"]


def fixture(root,manifest):
    for folder in ("service","candidate/service","originals"):
        (root/folder).mkdir(parents=True)
    (root/"replica-only").write_text("MARS_REPLICA_ONLY\n")
    for lock in ("transition.lock","r4.lock"):
        (root/lock).write_bytes(b"LOCK")
    before={}
    after={}
    for name in SWAP["FILES"]:
        installed=(INSTALL/name).read_bytes()
        candidate=(CANDIDATE/name).read_bytes()
        before[name]=digest(installed)
        after[name]=digest(candidate)
        need(before[name]==manifest["installedDependencies"][name] and
             after[name]==manifest["stagedFiles"][name],"INSTALLED_OR_CANDIDATE_DRIFT")
        (root/name).write_bytes(installed)
        (root/"candidate"/name).write_bytes(candidate)
    command=SWAP["COMMAND"]
    for folder,files in ((root,before),(root/"candidate",after)):
        raw=encode({"state":"STOPPED","serviceConfigSha256":files["service/service-config.json"]})
        (folder/command).write_bytes(raw)
        files[command]=digest(raw)
    reservation=manifest["reservation"]
    sources={"active.json":REGISTRY/"active.json",
             "acquired.json":REGISTRY/f"{reservation}-acquired.json",
             "original.json":REGISTRY/f"{reservation}-original.json",
             "historical-dispatch.json":ARCHIVE/"probe-dispatch.json",
             "historical-terminal.json":ARCHIVE/"probe-terminal.json"}
    preserved={}
    for dest,source in sources.items():
        data=source.read_bytes()
        (root/dest).write_bytes(data)
        preserved[dest]=digest(data)
    worker=json.loads((root/"candidate/worker-config.json").read_bytes())
    for name,field in (("active.json","activeSha256"),("acquired.json","acquiredSha256"),("original.json","originalSha256")):
        need(preserved[name]==worker[field],"REGISTRY_SCOPE")
    (root/SWAP["READY"]).write_bytes(encode({"before":before,"candidate":after,"preserved":preserved,
                                            "candidateManifestSha256":SWAP["FROZEN_MANIFEST"]}))
    return before,after,preserved


def command(root,action,cut,expected=0,detail=None):
    child=subprocess.run([sys.executable,"-I","-S","-B",str(SCRIPT),str(root),action,str(cut)],
                         capture_output=True,text=True,timeout=10)
    need(child.returncode==expected and (detail is None or detail in child.stdout+child.stderr),
         f"SUBPROCESS_DIVERGED:{action}:{cut}:{child.returncode}:{child.stderr}")
    return child.stdout.strip()


def check(root,desired,preserved):
    need(SWAP["snapshot"](root)==desired,"STATE_DIVERGED")
    SWAP["guard"](root,{"preserved":preserved})


def temp():
    return tempfile.TemporaryDirectory(prefix="mars-v12-scm-swap-",dir=Path("O:/"))


def main():
    report=Path(sys.argv[1])
    raw=(CANDIDATE/"manifest.json").read_bytes()
    need(digest(raw)==SWAP["FROZEN_MANIFEST"],"MANIFEST_DRIFT")
    manifest=json.loads(raw)
    interruption=[]
    for cut in range(6):
        with temp() as folder:
            root=Path(folder)
            before,after,preserved=fixture(root,manifest)
            command(root,"apply",cut,91)
            command(root,"apply",-1,1,"REPLICA_PENDING_USE_RECOVERY")
            command(root,"recover",3,91)
            recovered=command(root,"recover",-1)
            need(recovered=="ROLLED_BACK","RECOVERY_STATUS")
            check(root,before,preserved)
            need(command(root,"recover",-1)=="ALREADY_ROLLED_BACK","RECOVERY_REPLAY")
            interruption.append({"applyInterruptedAfter":cut,
                                 "rollbackInterruptedAfter":3,"resumedToOriginal":True})
    with temp() as folder:
        root=Path(folder)
        before,after,preserved=fixture(root,manifest)
        for name in ("transition.lock","r4.lock"):
            with SWAP["locked"](root/name):
                command(root,"apply",-1,1,"REPLICA_LOCK_BUSY")
            check(root,before,preserved)
        need(command(root,"apply",-1)=="COMMITTED","COMMIT_STATUS")
        check(root,after,preserved)
        need(command(root,"apply",-1)=="ALREADY_COMMITTED","COMMIT_REPLAY")
    refused={}
    for label,relative,error in (("foreign-live-file","service/workload.py","REPLICA_UNRECOGNIZED_ACTIVE"),
                                 ("historical-receipt-changed","historical-terminal.json","REPLICA_PRESERVED_RECORD"),
                                 ("candidate-tampered","candidate/service/workload.py","REPLICA_CANDIDATE_PIN"),
                                 ("backup-tampered","originals/service/workload.py","REPLICA_BACKUP_MISMATCH")):
        with temp() as folder:
            root=Path(folder)
            fixture(root,manifest)
            command(root,"apply",2,91)
            target=root/relative
            target.write_bytes(target.read_bytes()+b" ")
            observed=SWAP["snapshot"](root)
            command(root,"recover",-1,1,error)
            need(SWAP["snapshot"](root)==observed and not (root/"rolled-back.json").exists(),
                 "FAILURE_MUTATED_REPLICA")
            refused[label]=error
    output={"schema":"BKL046_MARS_V12_SCM_SWAP_REPLICA_V1","candidateManifestSha256":digest(raw),
            "interruptionScenarios":interruption,"locksContendedFromSeparateProcess":2,
            "historicalRecordsPreserved":True,"idempotentCommit":True,"guardRejections":refused,
            "scmWasEmulated":True,"realServiceChanged":False,"canonicalRegistryChanged":False,
            "pixInsightStarted":False}
    with report.open("xb") as file:
        file.write(encode(output))
    print(digest(report.read_bytes()))


if __name__=="__main__":
    main()