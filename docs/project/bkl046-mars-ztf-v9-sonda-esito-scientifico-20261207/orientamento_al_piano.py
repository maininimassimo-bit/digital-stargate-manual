"""Derive the reviewable science layout only from authenticated orientation artifacts."""
from base64 import b64decode,b64encode
from contextlib import ExitStack
from datetime import datetime
from hashlib import file_digest,sha256
import json
import os
from pathlib import Path
import re
import subprocess
from uuid import UUID

from chiudi_sonda import EXIT,FRAME,FRAME_CAP,INTENT,PENDING,PERMIT,RECEIPT_CAP,read_observation
from conferma import PIN,require,wire
from controlla_sonda import PINS,R4
from fonte_r4 import from_pairs,identity,open_record,record_identity
from ricevuta_orientamento import RESULT
from rilascio import verify_orientation_evidence
from vault_dpapi import NODE,NODE_PIN
from verifica import OPERATION

DESCRIPTOR="3ff4d09d4eccf9226f5fbd16fc0810e10f0d8a1a9f037fe354cff17cf2b960f7"
POLICY="BKL046_ZTF_ORIENTATION_HANDOFF_POLICY_V1"
VERIFY_JS="""const c=require("node:crypto"),fs=require("node:fs");
const x=JSON.parse(fs.readFileSync(0,"utf8"));
const k=c.createPublicKey({key:Buffer.from(x.key,"base64"),format:"der",type:"spki"});
process.exit(k.asymmetricKeyType==="ed25519" &&
c.verify(null,Buffer.from(x.body,"base64"),k,Buffer.from(x.signature,"base64"))?0:1);"""


def digest(data):
    return sha256(data).hexdigest()


def decoded(raw):
    row=json.loads(raw,object_pairs_hook=from_pairs)
    require(type(row) is dict and wire(row)==raw,"ZTF_HANDOFF_JSON")
    return row


def verify_permit(saved,policy):
    require(set(saved)=={"body","signature"},"ZTF_HANDOFF_PACKET")
    body=saved["body"]
    require(type(body) is dict and set(body)==
        {"schema","request","claimSha256","sessionNonce","grantSha256","notBeforeMs","expiresAtMs"} and
        body["schema"]=="ZTF_ORIENTATION_ACTION_PERMIT_V1" and
        body["sessionNonce"]==policy["sessionNonce"] and body["grantSha256"]==policy["grantSha256"],
        "ZTF_HANDOFF_SIGNER_SCOPE")
    start,end=body["notBeforeMs"],body["expiresAtMs"]
    require(type(start) is int and type(end) is int and 0<start<end<=start+10000 and
        len(b64decode(saved["signature"],validate=True))==64,"ZTF_HANDOFF_SIGNATURE_FORMAT")
    node_pin=identity(NODE)
    with open_record(NODE) as held:
        require(file_digest(held,"sha256").hexdigest()==NODE_PIN and identity(NODE)==node_pin,
                "ZTF_HANDOFF_VERIFIER")
        request=wire(dict(key=policy["operatorSpki"],body=b64encode(wire(body)).decode("ascii"),
                          signature=saved["signature"]))
        result=subprocess.run([str(NODE),"-e",VERIFY_JS],input=request,capture_output=True,timeout=4,
                              creationflags=subprocess.CREATE_NO_WINDOW)
        require(not result.stdout and not result.stderr and result.returncode==0 and identity(NODE)==node_pin,
                "ZTF_HANDOFF_SIGNATURE")
    return start,end


def _derive_layout(*,work,state,policy_raw,policy_sha256):
    require(type(policy_raw) is bytes and 0<len(policy_raw)<=4096 and PIN.fullmatch(policy_sha256) and
            digest(policy_raw)==policy_sha256,"ZTF_HANDOFF_POLICY_PIN")
    policy=decoded(policy_raw)
    require(set(policy)=={"schema","reservation","orientationSubjectSha256","grantSha256","sessionNonce",
                "operatorSpki","operatorSpkiSha256","profileSlot","maxArcsec"} and policy["schema"]==POLICY and
            all(PIN.fullmatch(policy[key]) for key in ("orientationSubjectSha256","grantSha256","operatorSpkiSha256")) and
            re.fullmatch(r"[a-f0-9]{32}",policy["sessionNonce"]) and
            2<=policy["profileSlot"]<=256 and type(policy["profileSlot"]) is int and
            type(policy["maxArcsec"]) in (int,float) and 0<policy["maxArcsec"]<=0.05 and
            digest(b64decode(policy["operatorSpki"],validate=True))==policy["operatorSpkiSha256"],"ZTF_HANDOFF_POLICY")
    reservation=policy["reservation"]
    uid=UUID(reservation)
    root,state=Path(work),Path(state)
    require(uid.version==4 and str(uid)==reservation and root.name==reservation and root.drive=="O:" and
        root.resolve(strict=True)==root and state.resolve(strict=True)==state,"ZTF_HANDOFF_LOCATION")
    directory_pins={path:identity(path,directory=True) for path in (root,state)}
    names={root/EXIT:8192,root/FRAME:FRAME_CAP,root/INTENT:8192,root/PENDING:RECEIPT_CAP,
           root/PERMIT:4096,root/RESULT:RECEIPT_CAP}
    for leaf in ("acquired","original","released"):
        names[state/f"{reservation}-{leaf}.json"]=8192
    with ExitStack() as stack:
        records={}
        for path,cap in names.items():
            pinned=identity(path)
            handle=stack.enter_context(open_record(path))
            raw=handle.read(cap+1)
            require(0<len(raw)<=cap and identity(path)==pinned==record_identity(os.fstat(handle.fileno())),
                    "ZTF_HANDOFF_FILE")
            records[path]=(raw,pinned,handle)
        exit_raw=records[root/EXIT][0]
        exit_record=decoded(exit_raw)
        admitted,proof=exit_record["admission"],exit_record["proof"]
        require(admitted["reservation"]==reservation,"ZTF_HANDOFF_ADMISSION")
        verify_orientation_evidence(root/EXIT,exit_raw,reservation=reservation,admitted=admitted,
                                    claim_sha256=proof["claimSha256"],require_permit=True)
        packet=decoded(records[root/PERMIT][0])
        require(packet["body"]["claimSha256"]==proof["claimSha256"],"ZTF_HANDOFF_CLAIM")
        start,end=verify_permit(packet,policy)
        acquired,original,released=(records[state/f"{reservation}-{leaf}.json"][0] for leaf in ("acquired","original","released"))
        acquired_row,original_row,receipt=(json.loads(raw,object_pairs_hook=from_pairs) for raw in (acquired,original,released))
        require(digest(acquired)==admitted["activeSha256"] and digest(original)==admitted["originalSha256"] and
                acquired_row["operation"]==OPERATION and acquired_row["milestone"]=="BKL-046" and
                acquired_row["reservation"]==reservation and original_row["pid"]==admitted["originalParentPid"] and
                set(receipt)==set(acquired_row)|{"parentExitCode","releasedUTC"} and
                all(type(receipt[key]) is type(value) and receipt[key]==value for key,value in acquired_row.items()) and
                type(receipt["parentExitCode"]) is int and receipt["parentExitCode"]==0,"ZTF_HANDOFF_R4_RECEIPT")
        instant=datetime.fromisoformat(receipt["releasedUTC"])
        require(instant.utcoffset() is not None and instant.utcoffset().total_seconds()==0 and
                start<=round(instant.timestamp()*1000)<=end+30000,"ZTF_HANDOFF_R4_TIME")
        observed=decoded(records[root/RESULT][0])
        raw,_,scope=read_observation(root,admitted,dict(pid=proof["pid"],creationFiletime=proof["creationFiletime"]),
                                     proof["scriptSha256"],policy["maxArcsec"])
        require(raw==records[root/RESULT][0] and scope["subjectSha256"]==policy["orientationSubjectSha256"],
                "ZTF_HANDOFF_SCIENCE_SCOPE")
        orientation={key:dict(transform=row["transform"],pixelCenterOffset=row["pixelCenterOffset"],
                     maxArcsec=policy["maxArcsec"]) for key,row in observed["selected"].items()}
        layout=wire(dict(schema="BKL046_ZTF_NATIVE_REVIEWED_LAYOUT_V1",descriptorSha256=DESCRIPTOR,
                         profileSlot=policy["profileSlot"],orientation=orientation))
        require(all(identity(path,directory=True)==old for path,old in directory_pins.items()) and
                all(identity(path)==old==record_identity(os.fstat(handle.fileno()))
                    for path,(_,old,handle) in records.items()),"ZTF_HANDOFF_DRIFT")
        return layout,dict(policySha256=policy_sha256,layoutSha256=digest(layout),reservation=reservation,
                           r4ReleaseSha256=digest(released),operatorPermitSha256=digest(records[root/PERMIT][0]))


def derive_native_layout(*,work,policy_raw,policy_sha256):
    """Call only with a policy digest from the independent reviewed production trust channel."""
    require(os.environ.get("COMPUTERNAME","").upper()=="DSG-SHARED" and
        all(digest((R4/name).read_bytes())==pin for name,pin in PINS.items()),"ZTF_HANDOFF_R4_INSTALLATION")
    return _derive_layout(work=work,state=R4/"state",policy_raw=policy_raw,policy_sha256=policy_sha256)
