"""Verify administrative relocation and the protected dispatch manifest on NTFS."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT=Path(__file__).resolve().parent
INSTALL=runpy.run_path(str(ROOT/"installa.py"))
ASK=ROOT.parent/"BKL046-MARS-DECam-Installazione-Deployment-R5-20261210/collauda.py"


def refuse(action,reason):
    try:
        action()
    except ValueError as error:
        assert str(error)==reason,str(error)
    else:
        raise AssertionError(reason)


if __name__=="__main__":
    owner,=sys.argv[1:]
    INSTALL["load"](ASK,"9c4093383403127a37940c3cc6c0da9241514520d4dbf97c60fb0f0c3e74ac03")
    ask=runpy.run_path(str(ASK))["ask"]
    with TemporaryDirectory(prefix="decam-receipt-admin-relocated-") as work:
        root=Path(work).resolve()
        installed=INSTALL["install"](root,owner)
        path=Path(installed["activation"])
        activation=INSTALL["load"](path,INSTALL["ACTIVATOR_PIN"])
        target=path.parent.parent
        layout,ops,helper,ship,access,scm,actuator,service=activation["runtime"](target)
        for role,sid in layout["ROLES"].items():
            ask(path,sid,[],[0x120089,2,4,0x40000,0x80000])
            ask(path.with_name("layout.py"),sid,[],[0x120089,2,4,0x40000,0x80000])
        assert all(Path(module["__file__"]).is_relative_to(target)
                   for module in (layout,ops,helper,ship,access,scm,actuator,service))
        proof=service["load"](service["TRUST"])
        observed=proof["live"]()
        assert observed["status"] in ("PENDING_OWNER_ATTESTATION","ATTESTED")
        refuse(lambda:activation["review_records"](target,target/"approved.json",b"{}",{},
               lambda *_:None,json.loads),"DECAM_REVIEW_GATE_POLICY_UNATTESTED")
        refuse(lambda:INSTALL["install"](root,owner),"DECAM_RECEIPT_PACKAGE_EXISTS")
        readback=subprocess.run([sys.executable,"-I","-S","-B",path,"arb","a"*64],
                                capture_output=True,timeout=5)
        assert readback.returncode==13 and readback.stderr.strip()==b"DECAM_RECEIPT_ACTIVATION_ADMIN_CONTEXT"
    print(json.dumps({"runtimeFiles":installed["runtimeFiles"],"administrativeFiles":installed["administrativeFiles"],
                      "allActivatorCodeLoadedFromReplica":True,"fourScmBaselinesVerified":True,
                      "signersCannotReadAdministratorEntry":True,"unattestedPolicyAndDuplicateInstallRejected":True,
                      "liveAttestation":observed["status"],"serviceStarted":False,
                      "admissionRequested":False,"pixInsightStarted":False},indent=2))
