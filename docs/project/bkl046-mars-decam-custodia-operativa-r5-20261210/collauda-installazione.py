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
NODE=Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
ASK=API["BASE"]/"BKL046-MARS-DECam-Installazione-Deployment-R5-20261210/collauda.py"
LAUNCHER="S-1-5-21-1-2-3-43127"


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
                reader=LAUNCHER,verify_review=approval)
        receipt=complete()
        details=dict(receipt["readback"])
        identities=details.pop("custodyIdentities")
        assert details=={"controllerFiles":50,"deploymentFiles":33,"operatorFiles":51,
                         "policyLinkedToIssuanceIdentity":True}
        assert not receipt["servicesStarted"] and not receipt["serviceConfigurationChanged"]
        refuse(complete,"DECAM_R5_INSTALL_PREEXISTING_RECONCILE")
        before=json.loads((root/API["JOURNAL"]/"06-installed-inactive.json").read_bytes())
        assert before==receipt
        API["read"](ASK,"9c4093383403127a37940c3cc6c0da9241514520d4dbf97c60fb0f0c3e74ac03")
        ask=runpy.run_path(str(ASK))["ask"]
        service=API["load"](API["OPERATOR"])["OPERATOR"]
        for name,writer,reader in (("launcher-enrolled-r5",LAUNCHER,service),
                                    ("operator-actions-r5",service,LAUNCHER)):
            folder=output/name
            protected=[4,0x40,0x10000,0x40000,0x80000]
            ask(folder,writer,[0x1200ab],protected)
            ask(folder,reader,[0x1200a9],protected+[2])
            record=folder/"fixture.json"
            record.write_bytes(b"fixture")
            ask(record,writer,[0x12019f],[0x10000,0x40000,0x80000])
            ask(record,reader,[0x120089],[2,4,0x10000,0x40000,0x80000])
            record.unlink()
        API["read"](NODE,"b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484")
        verifier=r"""
            const assert=require('node:assert/strict');
            const fs=require('node:fs');
            const {storage}=require(process.argv[1]);
            const plan=JSON.parse(fs.readFileSync(0,'utf8'));
            const expected=plan.expected, root=plan.root;
            const bound=storage(expected,root);
            assert.throws(()=>storage({...expected,'operator-actions-r5':expected['launcher-enrolled-r5']},root),
                /DECAM_OPERATOR_ENTRY_CUSTODY/);
            const claim={operation:'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001',sessionNonce:'1'.repeat(32),
                enrollmentSha256:'2'.repeat(64),operatorGrantSha256:'3'.repeat(64),subjectSha256:'4'.repeat(64)};
            bound.claimStore.claim(claim);
            assert.throws(()=>bound.claimStore.claim(claim),/MARS_CLAIM_ALREADY_CONSUMED/);
        """
        matched=subprocess.run([NODE,"-e",verifier,ROOT/"avvia.cjs"],capture_output=True,timeout=10,
                               input=json.dumps({"root":str(output),"expected":identities}).encode())
        assert matched.returncode==0,matched.stderr
        consume=API["load"](("BKL046-MARS-DECam-Consumo-Operativo-V4-20261210/consumo.py",
            "3beb6fccc9180cb291167e8dd03b3e45615695c80eb5123cec535b63fa630c11"))
        for name,value in identities.items():
            pinned=tuple(map(int,value["python"].split(":")))
            consume["directory_fence"](output/name,pinned)()
        claim_raw,_=consume["read_record"](output/"launcher-enrolled-r5"/("1"*32+".json"))
        claim=json.loads(claim_raw)
        assert claim_raw==consume["original_claim"](claim)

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
                installers=(first,fail,fail,fail),readback=lambda:None)

        refuse(interrupted,"FIXTURE_INSTALL_INTERRUPTED")
        journal=root/API["JOURNAL"]
        retained=json.loads((journal/"90-retained.json").read_bytes())
        assert retained["completed"]==["controller-composition-r5"] and retained["inspectBeforeRetry"]
        assert not (journal/"06-installed-inactive.json").exists()
        refuse(interrupted,"DECAM_R5_INSTALL_PREEXISTING_RECONCILE")

    verification=subprocess.run([sys.executable,"-I","-S","-B",ROOT/"installa.py"],
                                input=b"{}",capture_output=True,timeout=10)
    assert verification.returncode==13 and verification.stderr.strip()==b"DECAM_R5_INSTALL_ADMIN_CONTEXT"
    print(json.dumps({"archiveSha256":sha256(archive).hexdigest(),"replica":receipt,
                      "actualScmSnapshotsCompared":True,"interruptedInstallRetained":True,
                      "restrictedAclMatricesVerified":True,"identitiesMatchedAcrossPythonAndNode":True,
                      "pythonConsumerAcceptedExactNodeClaimAndDirectoryFences":True,
                      "swappedIdentityAndNonceReplayRefused":True,
                      "automaticRetryRefused":True,"ordinaryTokenRefusedAtEntry":True,
                      "productionInstalled":False,"pixInsightStarted":False},indent=2))
