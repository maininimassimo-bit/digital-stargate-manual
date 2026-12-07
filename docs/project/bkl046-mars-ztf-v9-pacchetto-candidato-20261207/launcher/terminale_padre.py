"""Publish the held Orion proof, admit M20, and collect the same process's terminal receipt."""
from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
from threading import Event, Lock
from time import monotonic

from fonte_r4 import identity as verify_identity, open_record, record_identity
from m20_evidence import M20TerminalEvidence
from pubblicazione_orion import OrionPublication,wire,digest
from terminale import TerminalExchange

CORE=("operation","request","reservation","session")
ORION={"baseline":"calibratedImage","model":"model","treatment":"treatedImage","gaia":"gaiaObservation"}


def need(ok,error):
    if not ok:
        raise ValueError(error)


class TerminalCoordinator:
    def __init__(self, *, plan, admitted, owner, identity_for, permit_m20, review_console,
                 verify_diagnostic, verify_terminal, seconds):
        self._scope=dict(plan["scope"])
        self._slot={field:{**{key:self._scope[key] for key in CORE},
                 "field":field,"invocation":plan["fields"][field]["invocation"]} for field in ("Orion","M20")}
        self._binding={**self._slot["Orion"],"nonce":plan["nonce"],
                       "descriptorSha256":plan["launchDescriptorSha256"]}
        self._input=plan["fields"]["M20"]["spfc"]["inputFitsSha256"]
        self._plan_pin=plan["signedBindingSha256"]
        self._admitted=dict(admitted)
        root=Path(plan["xspd"]["directory"])
        need(root.drive=="O:" and root.is_absolute() and root.name==self._scope["reservation"] and
             all(admitted[key]==self._scope[key] for key in ("operation","session","reservation")) and
             self._slot["Orion"]["invocation"]!=self._slot["M20"]["invocation"] and
             0<seconds<=3600,"ZTF_PARENT_TERMINAL_SCOPE")
        self._dirs={p:verify_identity(p,directory=True) for p in (root,*root.parents)}
        self._transcript_path=root/"m20-terminal-transcript.json"
        self._owner=owner
        self._identity_for=identity_for
        self._permit=permit_m20
        self._review=review_console
        self._verify_diagnostic=verify_diagnostic
        self._verify_terminal=verify_terminal
        self._seconds=seconds
        self._orion,self._m20=Event(),Event()
        self._started_m20=Event()
        self._lock=Lock()
        self._active=False
        self._orion_result=self._m20_result=None
        self._transcript_pin=None
        self._complete=False

    def _record(self,event,key,value):
        with self._lock:
            need(not event.is_set(),"ZTF_PARENT_TERMINAL_REPLAY")
            setattr(self,key,deepcopy(value))
            event.set()

    def record_orion(self,result):
        need(result["field"]=="Orion" and result["pixels"]==9461760 and result["gridSamples"]==1089,
             "ZTF_PARENT_ORION_PROOF")
        self._record(self._orion,"_orion_result",result)

    def record_m20(self,result):
        need(self._started_m20.is_set() and all(result.get(key)==value for key,value in self._slot["M20"].items()),
             "ZTF_PARENT_M20_NOT_ADMITTED")
        self._record(self._m20,"_m20_result",result)

    def record_stage(self,protocol,field,result):
        if protocol=="orion":
            self.record_orion(result)
        if protocol=="mars" and field=="M20":
            self.record_m20(result)

    def consent(self,scope,invocation):
        return scope==self._scope and invocation==self._slot["M20"]["invocation"] and self._started_m20.wait(0.5)

    def _wait(self,event,guard,deadline):
        while not event.is_set():
            guard()
            left=deadline-monotonic()
            need(left>0,"ZTF_PARENT_TERMINAL_TIMEOUT")
            event.wait(min(left,0.2))
        guard()

    def _directory(self):
        need(all(verify_identity(p,directory=True)==old for p,old in self._dirs.items()),
             "ZTF_PARENT_TERMINAL_DIRECTORY")

    def serve(self,pipe,original,read):
        with self._lock:
            need(not self._active,"ZTF_PARENT_TERMINAL_REPLAY")
            self._active=True
        deadline=monotonic()+self._seconds

        def guard():
            original.check()
            need(monotonic()<deadline and read()==self._admitted,"ZTF_PARENT_TERMINAL_ADMISSION")
            self._directory()
            return True

        self._wait(self._orion,guard,deadline)
        slot=self._slot["Orion"]
        held={key:self._owner.stage_pin(slot,role) for key,role in ORION.items()}
        result=self._orion_result
        need(result["source"]==held["baseline"] and result["model"]==held["model"] and
             result["artifact"]==held["treatment"] and result["treatmentSha256"]==held["treatment"]["sha256"],
             "ZTF_PARENT_ORION_PINS")

        def verify_held(binding,proposed):
            guard()
            need(binding==self._binding and proposed==held and all(
                self._owner.stage_pin(slot,role)==held[name] for name,role in ORION.items()),"ZTF_PARENT_ORION_CUSTODY")
            return {**result,"gaia":held["gaia"]}

        publication=OrionPublication(pipe,binding=self._binding,verify_peer=lambda _:guard(),
                                     verify_held=verify_held,deadline=deadline)
        publication.accept(held)
        scope={**self._binding,**self._slot["M20"],"sequence":2,"orionProofSha256":publication.proof_sha256,
               "treatmentSha256":held["treatment"]["sha256"]}

        def emit(packet):
            guard()
            need(self._permit(dict(scope)) is True and 0<len(packet)<=2048,"ZTF_PARENT_M20_PERMISSION")
            guard()
            pipe.send_bytes(f"{len(packet):04x}".encode("ascii")+packet)

        grant=wire({**scope,"schema":"BKL046_ZTF_M20_CONTINUATION_GRANT_V1"})
        emit(grant)
        continued={**scope,"grantSha256":digest(grant)}
        need(publication._read()==wire({**continued,"schema":"BKL046_ZTF_M20_CONTINUATION_READ_V1"}),
             "ZTF_PARENT_M20_ACK")
        start=wire({**continued,"schema":"BKL046_ZTF_M20_CONTINUATION_START_V1"})
        emit(start)
        self._started_m20.set()

        self._wait(self._m20,guard,deadline)
        result=self._m20_result
        expected={**self._slot["M20"],"pid":original.pid,"processCreationFiletime":original.creation,
                  "atlasSha256":result["atlasSha256"],"channel":result["channel"],"stage":"POST_SPFC_BEFORE_MGC",
                  "inputSha256":self._input,"continuationStartSha256":digest(start)}
        evidence=M20TerminalEvidence(expected=expected,result=result,owner=self._owner,
            assert_live=lambda candidate:candidate==expected and guard(),identity_for=self._identity_for)

        def review(active,window,console):
            evidence.verify_window(active,window)
            return self._review(active,window,console)

        exchange=TerminalExchange(publication,expected=expected,start_frame=start,live=lambda _:guard(),
            acquire=evidence.acquire,review_console=review,verify_diagnostic=self._verify_diagnostic,
            verify_terminal=lambda active,receipt,held,verify:evidence.verify(
                active,receipt,held,verify,self._verify_terminal),
            baseline_pin=result["source"],signed_binding_sha256=self._plan_pin)
        outcome=exchange.run()
        guard()
        raw=exchange.transcript
        need(type(raw) is bytes and 0<len(raw)<=12288,"ZTF_PARENT_TERMINAL_TRANSCRIPT")
        with self._transcript_path.open("xb") as stream:
            need(stream.write(raw)==len(raw),"ZTF_PARENT_TERMINAL_TRANSCRIPT")
            stream.flush()
            os.fsync(stream.fileno())
        self._transcript_pin=(verify_identity(self._transcript_path),sha256(raw).hexdigest())
        need(self._read_transcript()==raw,"ZTF_PARENT_TERMINAL_TRANSCRIPT")
        guard()
        self._complete=True
        return dict(outcome=outcome,transcriptSha256=self._transcript_pin[1])

    def read_transcript(self):
        need(self._complete,"ZTF_PARENT_TERMINAL_NOT_READY")
        return self._read_transcript()

    def _read_transcript(self):
        need(self._transcript_pin is not None,"ZTF_PARENT_TERMINAL_NOT_READY")
        self._directory()
        expected,hash_hex=self._transcript_pin
        with open_record(self._transcript_path) as stream:
            raw=stream.read(12289)
            need(0<len(raw)<=12288 and verify_identity(self._transcript_path)==
                 record_identity(os.fstat(stream.fileno()))==expected and
                 sha256(raw).hexdigest()==hash_hex,"ZTF_PARENT_TERMINAL_TRANSCRIPT")
        return raw