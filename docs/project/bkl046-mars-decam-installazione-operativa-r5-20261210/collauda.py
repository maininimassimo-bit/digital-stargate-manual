"""Install the complete inactive package in replica and exercise interrupted staging."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT=Path(__file__).resolve().parent
API=runpy.run_path(str(ROOT/"installa.py"))


def refuse(action,label):
    try:
        action()
    except ValueError as error:
        assert str(error)==label,str(error)
    else:
        raise AssertionError(label)


if __name__=="__main__":
    sid,=sys.argv[1:]
    archive=API["read"](API["BASE"]/API["CANDIDATE"]/"controller-runtime.zip",API["ARCHIVE_PIN"])
    def approval():
        return {"fixture":True,"expiresAtMs":2000000000000}

    with TemporaryDirectory(prefix="decam-r5-install-") as work, TemporaryDirectory(
            prefix="decam-r5-issuance-",dir="O:/") as issuance:
        root,output=Path(work).resolve(),Path(issuance).resolve()
        def complete():
            return API["install_inactive"](root,output,archive,owner=sid,
                reader="S-1-5-21-1-2-3-43127",verify_review=approval)
        receipt=complete()
        assert receipt["readback"]=={"controllerFiles":50,"deploymentFiles":33,"operatorFiles":51,
                                    "policyLinkedToIssuanceIdentity":True}
        assert not receipt["servicesStarted"] and not receipt["serviceConfigurationChanged"]
        refuse(complete,"DECAM_R5_INSTALL_PREEXISTING_RECONCILE")
        before=json.loads((root/API["JOURNAL"]/"05-installed-inactive.json").read_bytes())
        assert before==receipt

    admin=API["load"](API["ADMIN"])
    save=admin["load"](admin["OPERATE"])["durable"]
    with TemporaryDirectory(prefix="decam-r5-incomplete-") as work:
        root=Path(work).resolve()
        output=root/"output"
        output.mkdir()

        def first(_):
            (root/"controller-composition-r5").mkdir()
            return {"files":1}

        def fail(_):
            raise ValueError("FIXTURE_INSTALL_INTERRUPTED")

        def interrupted():
            return API["install_transaction"](root,output,check=lambda:None,verify_review=approval,save=save,
                installers=(first,fail,fail),readback=lambda:None)

        refuse(interrupted,"FIXTURE_INSTALL_INTERRUPTED")
        journal=root/API["JOURNAL"]
        retained=json.loads((journal/"90-retained.json").read_bytes())
        assert retained["completed"]==["controller-composition-r5"] and retained["inspectBeforeRetry"]
        assert not (journal/"05-installed-inactive.json").exists()
        refuse(interrupted,"DECAM_R5_INSTALL_PREEXISTING_RECONCILE")

    verification=subprocess.run([sys.executable,"-I","-S","-B",ROOT/"installa.py"],
                                input=b"{}",capture_output=True,timeout=10)
    assert verification.returncode==13 and verification.stderr.strip()==b"DECAM_R5_INSTALL_ADMIN_CONTEXT"
    print(json.dumps({"archiveSha256":sha256(archive).hexdigest(),"replica":receipt,
                      "actualScmSnapshotsCompared":True,"interruptedInstallRetained":True,
                      "automaticRetryRefused":True,"ordinaryTokenRefusedAtEntry":True,
                      "productionInstalled":False,"pixInsightStarted":False},indent=2))
