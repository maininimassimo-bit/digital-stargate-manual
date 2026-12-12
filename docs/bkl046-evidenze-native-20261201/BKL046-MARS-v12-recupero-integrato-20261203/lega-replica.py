"""Connect an actual Qt test exit to the existing lab-only v12 disposition."""
import hashlib
import json
from pathlib import Path
import runpy
import sys
import tempfile

root, stage, replica, helper, archive = sys.argv[1:6]
folder=Path(root)
PIN="cd38d63018c26956a8ce41fb5523fe98d6b0973bb1d56468f0ed9d6043a51691"
def sha(raw):
    return hashlib.sha256(raw).hexdigest()

if (folder.parent!=Path(tempfile.gettempdir()).resolve(strict=True)
    or folder.resolve(strict=True)!=folder
    or not folder.name.startswith("dsg-mars-v12-recovery-lab-")):
    raise ValueError("INTEGRATION_LAB_ONLY")
if sha(Path(replica).read_bytes())!=PIN:
    raise ValueError("INTEGRATION_REPLICA_CHANGED")
ns=runpy.run_path(replica)
api=ns["support"](Path(helper))
reservation=ns["RES"]
pins=ns["PINS"]
encode=ns["encode"]

def require(value, reason):
    if not value:
        raise ValueError(reason)

def read(path, pin=None):
    raw=path.read_bytes()
    require(pin is None or sha(raw)==pin,"CLOSE_EVIDENCE_DIGEST")
    return json.loads(raw)

def identities(active_name="active.json"):
    return {"state":api["file_id"](folder),"lock":api["file_id"](folder/"host.lock"),
            **{name:api["file_id"](folder/(active_name if name=="active.json" else name)) for name in pins}}

def check_records(evidence, active_name="active.json"):
    require(identities(active_name)==evidence["identities"],"LAB_RECORD_IDENTITY_CHANGED")
    for name,pin in pins.items():
        local=folder/(active_name if name=="active.json" else name)
        require(sha(local.read_bytes())==pin,"LAB_ORIGINAL_CHANGED")
    require(not (folder/(reservation+"-released.json")).exists(),"LAB_ORDINARY_RELEASE_UNEXPECTED")

prepared=folder/"prepared.json"
if stage=="prepare":
    pid, birth, hwnd=map(int,sys.argv[6:9])
    require(pid not in (0,12004) and birth>0 and hwnd not in (0,66816),"BAD_TEST_PROCESS")
    for name,pin in pins.items():
        data=(Path(archive)/name).read_bytes()
        require(sha(data)==pin,"LAB_ARCHIVED_ORIGINAL_CHANGED")
        api["save_new"](folder/name,data)
    api["save_new"](folder/"host.lock",b"")
    payload=encode(dict(scope="LAB_ONLY", reservation=reservation, root=str(folder),
                        identity={"pid":pid,"creationFiletime":str(birth),"window":hwnd},
                        identities=identities()))
    api["save_new"](prepared,payload)
    print(sha(payload))
elif stage=="guard":
    evidence=read(prepared,sys.argv[6])
    require(evidence["scope"]=="LAB_ONLY" and evidence["root"]==str(folder)
            and evidence["reservation"]==reservation,"LAB_SCOPE_CHANGED")
    check_records(evidence)
    print("GUARD_OK")
elif stage=="apply":
    prepared_pin, close_file, close_pin=sys.argv[6:9]
    evidence=read(prepared,prepared_pin)
    require(evidence["scope"]=="LAB_ONLY" and evidence["root"]==str(folder)
            and evidence["reservation"]==reservation,"LAB_SCOPE_CHANGED")
    close_filename=Path(close_file)
    require(close_filename.parent==folder,"CLOSE_EVIDENCE_PATH")
    receipt=read(close_filename,close_pin)
    identity=evidence["identity"]
    require(read(folder/"attempt.json")==identity,"CLOSE_INTENT_IDENTITY")
    expected={**identity,"exitCode":0,"sameProcessHandle":True,"closeRequests":1,
              "reservationReleased":False}
    require(receipt==expected,"CLOSE_EVIDENCE_IDENTITY_OR_EXIT")
    history=ns["HISTORY"]
    check_records(evidence, history if (folder/history).exists() else "active.json")
    proof=folder/"LAB-ONLY.json"
    payload=encode(dict(scope="LAB_ONLY",reservation=reservation,root=str(folder),expectedExit=0,
                        identities=evidence["identities"],receiptSha256=close_pin,
                        preparedSha256=prepared_pin,attemptSha256=sha((folder/"attempt.json").read_bytes())))
    if not proof.exists():
        api["save_new"](proof,payload)
    require(proof.read_bytes()==payload,"LAB_PROOF_CHANGED")
    decision=ns["transition"](folder,proof,sha(payload),api,"none")
    check_records(evidence,history)
    print(json.dumps({"decisionSha256":decision,"proofSha256":sha(payload),"receiptSha256":close_pin,
                      "activeArchived":not (folder/"active.json").exists(),
                      "originalRecordsPreserved":True,"ordinaryReleaseCreated":False}))
else:
    raise ValueError("Bad integration phase")
