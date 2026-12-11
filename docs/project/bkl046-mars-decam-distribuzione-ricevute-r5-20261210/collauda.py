"""Verify the role-specific receipt runtime layout in an NTFS replica."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT=Path(__file__).resolve().parent
API=runpy.run_path(str(ROOT/"pacchetto.py"))
ASK=ROOT.parent/"BKL046-MARS-DECam-Installazione-Deployment-R5-20261210/collauda.py"
NODE=Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
PIN="477fc8961fcaed4ad5168084014cdcc8440675c44497bd0e2cb6d299e3d46214"
MANIFEST="81c7251e6dd1c94ad2804b929c39524b091a82cc4bdb07611a65a929b7b50c4a"


def refuse(action,label):
    try:
        action()
    except ValueError as error:
        assert str(error)==label,str(error)
    else:
        raise AssertionError(label)


if __name__=="__main__":
    sid,=sys.argv[1:]
    checked=API["checked"]
    checked(ASK,"9c4093383403127a37940c3cc6c0da9241514520d4dbf97c60fb0f0c3e74ac03")
    ask=runpy.run_path(str(ASK))["ask"]
    manifest=checked(ROOT/"manifest-runtime.json",MANIFEST)
    archive=checked(ROOT/"receiver-runtime.zip",PIN)
    checked(NODE,"b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484")
    assert len(API["inspect"](manifest,archive))==80
    with TemporaryDirectory(prefix="decam-receipt-runtime-") as work:
        parent=Path(work).resolve()
        def verify(runtime):
            entry=runtime/API["ENTRY"]
            worker=runtime/"BKL046-MARS-DECam-Dispatch-Ricevute-R5-20261210/emissione.cjs"
            launch=runtime/"BKL046-MARS-DECam-Fascicolo-Operativo-R5-Custodia-20261210/avvia.cjs"
            python=runpy.run_path(str(entry))
            for name in ("ROLE","TOKEN","STABLE","RETAIN","TRUST"):
                python["load"](python[name])
            loaded=subprocess.run([NODE,"-e",
                "require(process.argv[1]); console.log(Object.keys(require(process.argv[2]).installedPins()).length);",
                worker,launch],capture_output=True,timeout=12)
            assert loaded.returncode==0 and loaded.stdout.strip()==b"10",loaded.stderr
            denied=[2,4,0x10000,0x40000,0x80000]
            for role,principal in API["ROLES"].items():
                ask(entry,principal,[0x1200a9],denied)
                base=runtime/"roles"/role
                rival=next(value for key,value in API["ROLES"].items() if key!=role)
                for name in ("inbox","approved","outbox","consumed"):
                    compartment=base/name
                    ask(compartment,rival,[],[1,2,4])
                    ask(compartment,principal,[0x1200a9] if name in ("inbox","approved") else [0x1200ab],
                        denied if name in ("inbox","approved") else denied[1:])
                    record=compartment/"witness.json"
                    record.write_bytes(b"fixture")
                    try:
                        ask(record,rival,[],[1,2,4])
                        allow=([0x120089] if name in ("inbox","approved") else
                               [0x13019f] if name=="outbox" else [0x12019f])
                        reject=(denied if name in ("inbox","approved") else
                                [0x40000,0x80000] if name=="outbox" else [0x10000,0x40000,0x80000])
                        ask(record,principal,allow,reject)
                    finally:
                        record.unlink()

        action=lambda data:API["stage"](parent,manifest,data,owner=sid,verify_fixture=verify)
        refuse(lambda:action(archive+b"drift"),"DECAM_RECEIPT_PACKAGE_STAGE_PINS")
        installed=action(archive)
        verify(installed)
        refuse(lambda:action(archive),"DECAM_RECEIPT_PACKAGE_EXISTS")
        blocked=subprocess.run([sys.executable,"-I","-S","-B",installed/API["ENTRY"],"arb","a"*64],
                               capture_output=True,timeout=5)
        assert blocked.returncode==13 and blocked.stderr.strip()==b"DECAM_RECEIPT_SERVICE_CONTEXT",blocked.stderr
    print(json.dumps({"archiveSha256":PIN,"verifiedFiles":80,"actualRoleAclReadback":True,
                      "restrictedAclMatricesForAllFourRoles":True,"crossRoleReadAndWriteRefused":True,
                      "relocatedWorkerAndScientificPinsVerified":True,"changedArchiveAndExistingRootRefused":True,
                      "productionEntrypointRefusedReplica":True,"serviceStarted":False,
                      "commissionedKeysOpened":False,"admissionRequested":False,"pixInsightStarted":False},indent=2))
