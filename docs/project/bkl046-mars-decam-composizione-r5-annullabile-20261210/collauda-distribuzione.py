"""Verify one protected NTFS replica and load the relocated administrative dependencies."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
API = runpy.run_path(str(HERE/"distribuzione.py"))
BASE = HERE.parent
CHECK = BASE/"BKL046-MARS-DECam-Installazione-Deployment-R5-20261210/collauda.py"
READER = "S-1-5-21-1-2-3-43127"
PIN = "c9077ec300fc83bc28b53231de4af04f8aaa337eee6fc98bc0441bec2cffe81e"


def refuse(call, label):
    try:
        call()
    except ValueError as exc:
        assert str(exc) == label, str(exc)
    else:
        raise AssertionError(label)


if __name__ == "__main__":
    owner, = sys.argv[1:]
    checked = API["checked"]
    checked(CHECK, "9c4093383403127a37940c3cc6c0da9241514520d4dbf97c60fb0f0c3e74ac03")
    ask = runpy.run_path(str(CHECK))["ask"]
    archive = checked(HERE/"controller-runtime.zip", PIN)
    files = API["inspect"](archive)
    with TemporaryDirectory(prefix="decam-controller-distribution-") as work:
        parent = Path(work).resolve()

        def verify(path):
            for entry in (path, path/API["ENTRY"], path/API["COMPOSITION"]):
                ask(entry, READER, [0x1200a9], [2,4,0x10000,0x40000,0x80000])
            controller = runpy.run_path(str(path/API["ENTRY"]))
            for key in ("CHANNEL","ACCESS","DEPLOY","DELIVERY","OPERATE"):
                controller["load"](controller[key])
            deployment = controller["load"](controller["DEPLOY"])
            installer = deployment["load"](deployment["INSTALLER"])
            assert len(installer["material"]()) == 32
            operator = controller["load"](controller["OPERATE"])
            loader = runpy.run_path(str(operator["INSTALLER"]))
            checked(loader["DELIVERY"],loader["DELIVERY_PIN"])
            delivery = controller["load"](controller["DELIVERY"])
            trust = {"__name__":"relocated_trust_test","__file__":str(delivery["ATTEST"])}
            code = checked(delivery["ATTEST"], delivery["ATTEST_PIN"])
            exec(compile(code, str(delivery["ATTEST"]), "exec"), trust)
            rules = trust["contract"]()
            checked(rules["SOURCE"]/"verifica.cjs", trust["VERIFY_PIN"])
            checked(rules["SOURCE"]/"trust-candidato.json", rules["TRUST_SHA"])
            controller["read"](path/controller["COMPOSITION"][0], controller["COMPOSITION"][1])
            boot=runpy.run_path(str((path/API["ENTRY"]).with_name("ponte-avvio.py")))
            boot["load_channel"]()["protocol"]()
            checked((path/API["ENTRY"]).with_name("ingresso.py"),boot["ENTRY_PIN"])
            bridge=runpy.run_path(str(path/"BKL046-MARS-DECam-Sessione-Annullabile-R5-20261210/ponte.py"))
            assert bridge["load"]()["LIMITS"]==(210,95,60,5)

        def stage(content):
            return API["stage"](parent,content,PIN,owner=owner,reader=READER,verify_stage=verify)

        refuse(lambda:stage(archive+b"alterazione"),"DECAM_ADMIN_DISTRIBUTION_ARCHIVE_PIN")
        installed=stage(archive)
        verify(installed)
        refuse(lambda:stage(archive),"DECAM_ADMIN_DISTRIBUTION_ALREADY_PRESENT")
        launch=subprocess.run([sys.executable,"-I","-S","-B",installed/API["ENTRY"]],
                              input=b"{}",capture_output=True,timeout=8)
        assert launch.returncode==13 and launch.stderr.strip()==b"DECAM_ADMIN_CONTROL_ADMIN_CONTEXT"
    print(json.dumps({"archiveSha256":PIN,"verifiedFiles":len(files),"scopedNtfsAccess":True,
                      "relocatedAdministrativeDependenciesVerified":True,
                      "relocatedStartupDependenciesVerified":True,
                      "historicalTrustInputsVerified":True,"alteredArchiveRefused":True,
                      "existingTargetRefused":True,"ordinaryTokenRefusedAtEntry":True,
                      "productionInstalled":False,"serviceStarted":False,
                      "admissionRequested":False,"pixInsightStarted":False}, indent=2))
