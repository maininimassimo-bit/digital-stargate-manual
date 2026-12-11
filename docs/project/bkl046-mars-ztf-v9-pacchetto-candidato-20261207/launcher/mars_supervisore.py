"""Dispatch only the allowed MARS actions for the original admitted process."""
from base64 import b64decode, b64encode
from hashlib import sha256
import re
import secrets

from canale_scientifico import serve_bound_stage

PIN=re.compile(r"[a-f0-9]{64}")


def need(ok,error):
    if not ok:
        raise ValueError(error)


class MarsSupervisor:
    def __init__(self, *, scope, nonce, used_endpoints, stage, live_seconds):
        need(scope.get("field") in {"Orion","M20"} and isinstance(nonce,str) and
             re.fullmatch(r"[a-f0-9]{32}",nonce) and 0<live_seconds<=3600,"ZTF_MARS_SUPERVISOR_CONFIG")
        material=f"BKL046-ZTF-MARS:{scope['field']}:{nonce}".encode("ascii")
        self.endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+sha256(material).hexdigest()[:32]
        need(self.endpoint not in used_endpoints,"ZTF_MARS_SUPERVISOR_PIPE_ALIAS")
        self._scope=dict(scope)
        self._stage=stage
        self._live_seconds=live_seconds
        self._token=secrets.token_hex(32)
        self._state="NEW"
        self._ordinal=0
        self._marks={}
        self._used=False
        self._descriptor=None
        self._baseline=None
        self._console_claim=None
        self._console_buffer=None

    def launch_pin(self):
        return dict(endpoint=self.endpoint,tokenSha256=sha256(self._token.encode("ascii")).hexdigest())

    def serve(self,pipe,*,assert_peer_and_admission):
        need(not self._used,"ZTF_MARS_SUPERVISOR_REPLAY")
        self._used=True
        return serve_bound_stage(pipe,protocol="MARS",scope=self._scope,token=self._token,
            live_seconds=self._live_seconds,assert_peer_and_admission=assert_peer_and_admission,
            dispatch=self._dispatch,completed=lambda:self._state=="VERIFIED",max_requests=160)

    def _dispatch(self,action,detail):
        state=self._state
        if action=="descriptor":
            need(state=="NEW" and set(detail)=={"baseline"},"ZTF_MARS_SUPERVISOR_ORDER")
            self._descriptor=self._stage.descriptor(detail["baseline"])
            self._baseline=dict(detail["baseline"])
            self._state="DESCRIBED"
            return self._descriptor
        need(state!="NEW","ZTF_MARS_SUPERVISOR_ORDER")
        self._stage.assert_retained_inputs()
        if action=="source":
            need(state in {"DESCRIBED","PREPARED","ENDED"} and
                 detail=={"baseline":self._baseline,"path":self._descriptor["inputXisf"]},
                 "ZTF_MARS_SUPERVISOR_BASELINE")
            return True
        if action=="atlas":
            need(state in {"DESCRIBED","ENDED"} and detail=={"path":self._descriptor["atlasPath"],
                "sha256":self._descriptor["atlasSha256"]},"ZTF_MARS_SUPERVISOR_ATLAS")
            return True
        if action=="consoleReady":
            need(state=="DESCRIBED" and not detail,"ZTF_MARS_SUPERVISOR_ORDER")
            self._state="CONSOLE_READY"
            return True
        if action=="outputReady":
            need(state=="CONSOLE_READY" and detail=={"path":self._descriptor["outputXisf"]},
                 "ZTF_MARS_SUPERVISOR_ORDER")
            self._stage.assert_fresh_output(detail["path"])
            self._state="PREPARED"
            return True
        if action=="mark":
            marks={"PREPARED":("MGC_START","RUNNING"),"RUNNING":("MGC_END","ENDED"),
                   "HELD":("MGC_MODEL_READBACK","REREAD")}
            need(state in marks and detail=={"name":marks[state][0]},"ZTF_MARS_SUPERVISOR_ORDER")
            self._ordinal+=1
            self._marks[marks[state][0]]=self._ordinal
            self._state=marks[state][1]
            return self._ordinal
        if action=="consoleBegin":
            claim=detail.get("file")
            need(state=="ENDED" and self._console_claim is None and set(detail)=={"file"} and
                 type(claim) is dict and set(claim)=={"sha256","byteLength"} and
                 type(claim["byteLength"]) is int and 0<claim["byteLength"]<=1024**2 and
                 isinstance(claim["sha256"],str) and PIN.fullmatch(claim["sha256"]),
                 "ZTF_MARS_SUPERVISOR_CONSOLE_BEGIN")
            self._console_claim=dict(claim)
            self._console_buffer=bytearray()
            self._state="CONSOLE_TRANSFER"
            return True
        if action=="consoleChunk":
            need(state=="CONSOLE_TRANSFER" and set(detail)=={"offset","base64"} and
                 type(detail["offset"]) is int and detail["offset"]==len(self._console_buffer) and
                 isinstance(detail["base64"],str) and 0<len(detail["base64"])<=10924,
                 "ZTF_MARS_SUPERVISOR_CONSOLE_CHUNK")
            try:
                chunk=b64decode(detail["base64"],validate=True)
            except ValueError as error:
                raise ValueError("ZTF_MARS_SUPERVISOR_CONSOLE_CHUNK") from error
            remaining=self._console_claim["byteLength"]-len(self._console_buffer)
            need(remaining>0 and len(chunk)==min(8192,remaining) and
                 b64encode(chunk).decode("ascii")==detail["base64"],"ZTF_MARS_SUPERVISOR_CONSOLE_CHUNK")
            self._console_buffer.extend(chunk)
            return len(self._console_buffer)
        if action=="consoleCommit":
            need(state=="CONSOLE_TRANSFER" and not detail and
                 len(self._console_buffer)==self._console_claim["byteLength"] and
                 sha256(self._console_buffer).hexdigest()==self._console_claim["sha256"],
                 "ZTF_MARS_SUPERVISOR_CONSOLE_PROOF")
            data=bytes(self._console_buffer)
            self._console_buffer=None
            result=self._stage.hold_console(self._console_claim,data)
            self._state="ENDED"
            return result

        if action=="holdModel":
            need(state=="ENDED" and set(detail)=={"file"},"ZTF_MARS_SUPERVISOR_ORDER")
            result=self._stage.hold_model(detail["file"])
            self._state="HELD"
            return result
        need(action=="readback" and state in {"ENDED","REREAD"} and set(detail)=={"observation"} and
             type(detail["observation"]) is dict,"ZTF_MARS_SUPERVISOR_ORDER")
        obs=detail["observation"]
        model=obs.get("model")
        need(obs.get("startOrdinal")==self._marks["MGC_START"] and obs.get("endOrdinal")==self._marks["MGC_END"] and
             ((state=="ENDED" and model is None) or (state=="REREAD" and isinstance(model,dict) and
             model.get("endOrdinal")==self._marks["MGC_MODEL_READBACK"])),"ZTF_MARS_SUPERVISOR_ORDINAL")
        result=self._stage.evaluate(obs)
        self._state="VERIFIED"
        return result
