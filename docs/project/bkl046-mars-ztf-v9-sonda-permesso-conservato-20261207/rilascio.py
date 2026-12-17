"""Verify close evidence, then ask the R4 guardian for release after the parent exits."""
from datetime import datetime
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
from queue import Queue, Empty
import re
from threading import Thread

from conferma import require, wire
from fonte_r4 import RECORD_LIMIT, from_pairs, identity, kernel, open_record, record_identity


def guarded_bytes(path):
    before=identity(path)
    with open_record(path) as stream:
        raw=stream.read(RECORD_LIMIT+1)
        require(0<len(raw)<=RECORD_LIMIT and len(raw)==before[3] and
                record_identity(os.fstat(stream.fileno()))==before==identity(path),
                "ZTF_RELEASE_RECORD_DRIFT")
        return raw


def missing(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return True
    return False


def write_exit_evidence(path,*,admitted,proof,authorize_release):
    require(set(proof)=={"reservation","terminalSha256","frameSha256","pid","creationFiletime",
                        "exitCode","windowGone","originalHandleVerified"} and
            proof["reservation"]==admitted["reservation"] and proof["exitCode"]==0 and
            proof["windowGone"] is True and proof["originalHandleVerified"] is True and
            type(proof["pid"]) is int and proof["pid"]!=admitted["originalParentPid"],
            "ZTF_RELEASE_CLOSE_PROOF")
    decision=authorize_release(dict(proof))
    require(decision and set(decision)=={"action","reservation","claimSha256"} and decision["action"]=="RELEASE" and
            decision["reservation"]==admitted["reservation"] and re.fullmatch(r"[a-f0-9]{64}",decision["claimSha256"]),
            "ZTF_RELEASE_PERMIT")
    body=wire(dict(schema="BKL046_NATIVE_EXIT_RELEASE_V1",admission=admitted,proof=proof,decision=decision))
    with Path(path).open("xb") as target:
        require(target.write(body)==len(body),"ZTF_RELEASE_EVIDENCE_WRITE")
        target.flush()
        os.fsync(target.fileno())
    require(guarded_bytes(path)==body,"ZTF_RELEASE_EVIDENCE_READBACK")
    return sha256(body).hexdigest()


def read_reply(stream,seconds,maximum=2048):
    require(0<maximum<=32768,"ZTF_RELEASE_REPLY_LIMIT")
    channel=Queue(maxsize=1)
    Thread(target=lambda:channel.put(stream.readline(maximum+1)),daemon=True).start()
    try:
        row=channel.get(timeout=seconds)
    except Empty as exc:
        raise ValueError("ZTF_RELEASE_GUARDIAN_TIMEOUT") from exc
    require(0<len(row)<=maximum and row.endswith(b"\n"),"ZTF_RELEASE_GUARDIAN_REPLY")
    return json.loads(row,object_pairs_hook=from_pairs)


def process_exited(process,witness,seconds):
    code=process.wait(timeout=seconds)
    require(process.pid==witness.pid and witness.handle and
            kernel.WaitForSingleObject(witness.handle,0)==0,
            "ZTF_RELEASE_PARENT_HANDLE")
    times=[w.FILETIME() for _ in range(4)]
    require(kernel.GetProcessTimes(witness.handle,*(ct.byref(it) for it in times)),
            "ZTF_RELEASE_PARENT_HANDLE")
    require((times[0].dwHighDateTime<<32|times[0].dwLowDateTime)==witness.creation,
            "ZTF_RELEASE_PARENT_IDENTITY")
    return code


class R4Release:
    def __init__(self, *, state, authority, guardian, parent, witness, claim_sha256):
        require(isinstance(claim_sha256,str) and re.fullmatch(r"[a-f0-9]{64}",claim_sha256),
                "ZTF_RELEASE_CLAIM_CONFIGURATION")
        self._claim_sha256=claim_sha256
        self._state=Path(state)
        self._identity=identity(self._state,directory=True)
        require(self._state==authority.state and self._identity==authority.directory_id,"ZTF_RELEASE_REGISTRY_SCOPE")
        self._admitted=authority.read()
        require(parent.pid==witness.pid==self._admitted["originalParentPid"] and
                witness.session==self._admitted["session"] and guardian.pid==authority.guardian.pid,
                "ZTF_RELEASE_PROCESS_SCOPE")
        self._guardian,self._parent,self._witness=guardian,parent,witness
        self._guard_witness=authority.guardian
        self._reservation=self._admitted["reservation"]
        self._active=self._state/"active.json"
        self._acquired=self._state/f"{self._reservation}-acquired.json"
        self._original=self._state/f"{self._reservation}-original.json"
        self._released=self._state/f"{self._reservation}-released.json"
        self._original_ids={path:identity(path) for path in (self._acquired,self._original)}
        self._active_id=identity(self._active)
        self._active_raw=guarded_bytes(self._active)
        self._original_raw=guarded_bytes(self._original)
        self._check(held=True)
        self._attempted=False

    def _check(self,*,held):
        require(identity(self._state,directory=True)==self._identity,"ZTF_RELEASE_REGISTRY_SCOPE")
        require(all(identity(path)==old for path,old in self._original_ids.items()),
                "ZTF_RELEASE_ORIGINAL_IDENTITIES")
        require(guarded_bytes(self._acquired)==self._active_raw and
                sha256(self._active_raw).hexdigest()==self._admitted["activeSha256"] and
                guarded_bytes(self._original)==self._original_raw and
                sha256(self._original_raw).hexdigest()==self._admitted["originalSha256"],
                "ZTF_RELEASE_ORIGINAL_RECORDS")
        if held:
            require(identity(self._active)==self._active_id and guarded_bytes(self._active)==self._active_raw and missing(self._released),
                    "ZTF_RELEASE_NOT_HELD")

    def _verify_evidence(self,path,raw):
        record=json.loads(raw,object_pairs_hook=from_pairs)
        require(wire(record)==raw and set(record)=={"schema","admission","proof","decision"} and
                record["schema"]=="BKL046_NATIVE_EXIT_RELEASE_V1" and record["admission"]==self._admitted and
                record["proof"]["reservation"]==self._reservation and
                record["proof"]["exitCode"]==0 and record["proof"]["windowGone"] is True and
                record["proof"]["originalHandleVerified"] is True and
                type(record["decision"]) is dict and set(record["decision"])=={"action","reservation","claimSha256"} and
                record["decision"]["action"]=="RELEASE" and record["decision"]["reservation"]==self._reservation,
                "ZTF_RELEASE_EVIDENCE_SCOPE")
        require(record["decision"]["claimSha256"]==self._claim_sha256,"ZTF_RELEASE_CLAIM_PIN")

    def commit(self, evidence, evidence_sha256, seconds=8):
        require(0<seconds<=30 and not self._attempted,"ZTF_RELEASE_REPLAY")
        self._attempted=True
        require(process_exited(self._parent,self._witness,seconds)==0,"ZTF_RELEASE_PARENT_FAILED")
        self._guard_witness.check()
        self._check(held=True)
        raw=guarded_bytes(evidence)
        require(sha256(raw).hexdigest()==evidence_sha256,"ZTF_RELEASE_EVIDENCE_PIN")
        self._verify_evidence(evidence,raw)
        self._guardian.stdin.write(b'{"command":"RELEASE"}\n')
        self._guardian.stdin.flush()
        require(read_reply(self._guardian.stdout,seconds)=={"status":"LEASE_RELEASED"} and
                self._guardian.wait(timeout=seconds)==0,"ZTF_RELEASE_GUARDIAN_ACK")
        self._check(held=False)
        require(missing(self._active),"ZTF_RELEASE_ACTIVE_PRESENT")
        receipt=guarded_bytes(self._released)
        body=json.loads(receipt,object_pairs_hook=from_pairs)
        original=json.loads(self._active_raw,object_pairs_hook=from_pairs)
        require(set(body)==set(original)|{"parentExitCode","releasedUTC"} and
                all(type(body[key]) is type(value) and body[key]==value for key,value in original.items()) and
                type(body["parentExitCode"]) is int and body["parentExitCode"]==0 and
                datetime.fromisoformat(body["releasedUTC"]).utcoffset().total_seconds()==0,
                "ZTF_RELEASE_RECEIPT_SCOPE")
        require(guarded_bytes(self._released)==receipt,"ZTF_RELEASE_RECEIPT_DRIFT")
        return dict(reservation=self._reservation,releaseSha256=sha256(receipt).hexdigest(),
                    exitEvidenceSha256=evidence_sha256,activeAbsent=True,originalRecordsVerified=True)


class OrientationRelease(R4Release):
    """Check the probe-specific completed observation and exit before contacting R4."""
    def __init__(self, *, require_permit=False, **kwargs):
        self._require_permit=require_permit
        super().__init__(**kwargs)
    def _verify_evidence(self,path,raw):
        from chiudi_sonda import EXIT,FRAME,FRAME_CAP,INTENT,PENDING,PERMIT,RECEIPT_CAP,read_held
        from permessi_sonda import release_request
        from ricevuta_orientamento import RESULT
        from verifica import OPERATION

        path=Path(path)
        root=path.parent
        require(path.name==EXIT and root.name==self._reservation and self._admitted["operation"]==OPERATION,
                "ZTF_ORIENTATION_RELEASE_DIRECTORY")
        row=json.loads(raw,object_pairs_hook=from_pairs)
        schema="BKL046_ZTF_ORIENTATION_EXIT_RELEASE_V1"
        fields={"schema","admission","proof","decision"}
        if self._require_permit:
            schema="BKL046_ZTF_ORIENTATION_SIGNED_EXIT_RELEASE_V1"
            fields.add("operatorPermitSha256")
        require(type(row) is dict and wire(row)==raw and set(row)==fields and
                row["schema"]==schema and row["admission"]==self._admitted,
                "ZTF_ORIENTATION_RELEASE_SCOPE")
        proof,decision=row["proof"],row["decision"]
        require(type(proof) is dict and set(proof)=={"action","operation","reservation","request","session","pid",
            "hwnd","creationFiletime","observationSha256","screenshotSha256","windowSha256","scriptSha256","claimSha256",
            "exitCode","windowGone","originalHandleVerified"} and proof["action"]=="CLOSE_ORIENTATION_PROBE" and
            proof["operation"]==OPERATION and proof["reservation"]==self._reservation and
            proof["session"]==self._admitted["session"] and type(proof["pid"]) is int and
            proof["pid"]!=self._admitted["originalParentPid"] and type(proof["exitCode"]) is int and
            proof["exitCode"]==0 and proof["windowGone"] is True and proof["originalHandleVerified"] is True and
            proof["claimSha256"]==self._claim_sha256,"ZTF_ORIENTATION_RELEASE_PROOF")
        require(decision==dict(action="RELEASE_ORIENTATION_PROBE",reservation=self._reservation,
            claimSha256=self._claim_sha256,observationSha256=proof["observationSha256"]),
            "ZTF_ORIENTATION_RELEASE_DECISION")
        if self._require_permit:
            packet,_=read_held(root/PERMIT,4096)
            require(sha256(packet).hexdigest()==row["operatorPermitSha256"],"ZTF_ORIENTATION_RELEASE_PERMIT_PIN")
            saved=json.loads(packet,object_pairs_hook=from_pairs)
            require(type(saved) is dict and wire(saved)==packet and set(saved)=={"body","signature"} and
                    saved["body"]["schema"]=="ZTF_ORIENTATION_ACTION_PERMIT_V1" and
                    saved["body"]["request"]==release_request(proof),"ZTF_ORIENTATION_RELEASE_PERMIT_SCOPE")
        receipt,_=read_held(root/RESULT,RECEIPT_CAP)
        require(sha256(receipt).hexdigest()==proof["observationSha256"],"ZTF_ORIENTATION_RELEASE_OBSERVATION")
        observation=json.loads(receipt,object_pairs_hook=from_pairs)
        require(observation["admission"]==self._admitted and all(observation[key]==proof[key]
                for key in ("pid","creationFiletime","scriptSha256")) and
                observation["rawObservations"]["scope"]["request"]==proof["request"],
                "ZTF_ORIENTATION_RELEASE_OBSERVATION")
        frame,_=read_held(root/FRAME,FRAME_CAP)
        require(sha256(frame).hexdigest()==proof["screenshotSha256"],"ZTF_ORIENTATION_RELEASE_FRAME")
        close=guarded_bytes(root/INTENT)
        intent=json.loads(close,object_pairs_hook=from_pairs)
        require(wire(intent)==close and intent["schema"]=="BKL046_ZTF_ORIENTATION_CLOSE_INTENT_V1" and
                intent["request"]=={key:value for key,value in proof.items()
                    if key not in {"windowGone","originalHandleVerified","exitCode"}} and
                sha256(wire(intent["window"])).hexdigest()==proof["windowSha256"] and
                all(intent["window"][key]==proof[key] for key in ("pid","session","hwnd","creationFiletime")),
                "ZTF_ORIENTATION_RELEASE_INTENT")

        pending,_=read_held(root/PENDING,RECEIPT_CAP)
        require(pending==wire(dict(intent,schema="BKL046_ZTF_ORIENTATION_CLOSE_OBSERVATION_V1")),
                "ZTF_ORIENTATION_RELEASE_PENDING")