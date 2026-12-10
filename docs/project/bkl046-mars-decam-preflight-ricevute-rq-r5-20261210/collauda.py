"""Verify administrative relocation and the protected dispatch manifest on NTFS."""
import json
from base64 import b64decode,b64encode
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
    owner,*output=sys.argv[1:]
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
        index=(target/"commissioning-index.json").read_bytes()
        assert activation["commissioning_index"](target)==index
        trust=target/"BKL046-MARS-DECam-Identita-V4-20261210/trust-candidato.json"
        fixture=subprocess.run([service["NODE"],ROOT/"fixture.cjs",target,trust,installed["commissioningIndexSha256"]],
                               capture_output=True,timeout=12)
        assert fixture.returncode==0,fixture.stderr
        packet=json.loads(fixture.stdout)

        def preflight(payload):
            return subprocess.run([service["NODE"],path.with_name("preflight.cjs")],
                                  input=json.dumps(payload).encode(),capture_output=True,timeout=12)

        ok=preflight(packet)
        assert ok.returncode==0,ok.stderr
        assert json.loads(ok.stdout)["indexSha256"]==installed["commissioningIndexSha256"]
        forged=preflight({**packet,"indexSha256":"a"*64})
        assert forged.returncode==13 and forged.stderr.strip()==b"DECAM_REVIEW_PREFLIGHT_INSTALLED_SCOPE"
        verdict=json.loads(b64decode(packet["verdict"]))
        verdict["signature"]=b64encode(bytes(64)).decode()
        raw=json.dumps(verdict).encode()
        approval=json.loads(b64decode(packet["approval"]))
        approval["evidenceSha256"]=activation["digest"](raw)
        forged=preflight({**packet,"verdict":b64encode(raw).decode(),
                         "approval":b64encode(json.dumps(approval).encode()).decode()})
        assert forged.returncode==13 and forged.stderr.strip()==b"DECAM_REVIEW_SIGNATURE",forged.stderr
        approval=json.loads(b64decode(packet["approval"]))
        approval["subjects"]["release"]="4"*64
        mismatched=preflight({**packet,"approval":b64encode(json.dumps(approval).encode()).decode()})
        assert mismatched.returncode==13 and mismatched.stderr.strip()==b"DECAM_REVIEW_PREFLIGHT_APPROVAL_SUBJECTS"
        rq=subprocess.run([service["NODE"],ROOT/"ricevute-test.cjs",target],capture_output=True,timeout=12)
        assert rq.returncode==0,rq.stderr
        assert not list((target/"roles/rq/consumed").iterdir())
        assert not list((target/"roles/arb/consumed").iterdir())
        if output:
            with Path(output[0]).open("xb") as writer:
                writer.write(index)
    print(json.dumps({"runtimeFiles":installed["runtimeFiles"],"administrativeFiles":installed["administrativeFiles"],
                      "allActivatorCodeLoadedFromReplica":True,"fourScmBaselinesVerified":True,
                      "signersCannotReadAdministratorEntry":True,"unattestedPolicyAndDuplicateInstallRejected":True,
                      "installedIndexSha256":installed["commissioningIndexSha256"],
                      "realCandidateMeasuredBeforeScm":True,"fixtureSignatureAcceptedWithoutConsumption":True,
                      "forgedSignatureAndWrongInstalledIndexRejected":True,
                      "differentAdministrativeSubjectsRejected":True,"rqReceiptChecks":json.loads(rq.stdout),
                      "liveAttestation":observed["status"],"serviceStarted":False,
                      "admissionRequested":False,"pixInsightStarted":False},indent=2))
