"""Supervise the Orion working copy and same-handle XISF receipt over the process pipe."""
from hashlib import sha256
import re
import secrets

from canale_scientifico import serve_bound_stage


def need(ok,error):
    if not ok:
        raise ValueError(error)


class OrionSupervisor:
    def __init__(self, *, scope, nonce, used_endpoints, treatment, live_seconds):
        need(scope.get("field")=="Orion" and isinstance(nonce,str) and
             re.fullmatch(r"[a-f0-9]{32}",nonce) and 0<live_seconds<=3600,"ZTF_ORION_SUPERVISOR_CONFIG")
        material=f"BKL046-ZTF-ORION:Orion:{nonce}".encode("ascii")
        self.endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+sha256(material).hexdigest()[:32]
        need(self.endpoint not in used_endpoints,"ZTF_ORION_SUPERVISOR_PIPE_ALIAS")
        self._scope=dict(scope)
        self._treatment=treatment
        self._live_seconds=live_seconds
        self._token=secrets.token_hex(32)
        self._state="NEW"
        self._used=False
        self._saved=None

    def launch_pin(self):
        return dict(endpoint=self.endpoint,tokenSha256=sha256(self._token.encode("ascii")).hexdigest())

    def serve(self,pipe,*,assert_peer_and_admission):
        need(not self._used,"ZTF_ORION_SUPERVISOR_REPLAY")
        self._used=True
        return serve_bound_stage(pipe,protocol="ORION",scope=self._scope,token=self._token,
            live_seconds=self._live_seconds,assert_peer_and_admission=assert_peer_and_admission,
            dispatch=self._dispatch,completed=lambda:self._state=="VERIFIED")

    def _dispatch(self,action,detail):
        if action=="reserve":
            need(self._state=="NEW" and set(detail)=={"baseline","model","path"},"ZTF_ORION_SUPERVISOR_ORDER")
            self._treatment.reserve(baseline=detail["baseline"],model=detail["model"],output=detail["path"])
            self._state="RESERVED"
            return True
        if action=="hold":
            need(self._state=="RESERVED" and set(detail)=={"file"},"ZTF_ORION_SUPERVISOR_ORDER")
            self._saved=self._treatment.verify_saved(detail["file"])
            self._state="HELD"
            return self._saved
        need(action=="readback" and self._state=="HELD" and set(detail)=={
             "artifact","pixels","medianEncoded"},"ZTF_ORION_SUPERVISOR_ORDER")
        need(detail=={name:self._saved[name] for name in detail},"ZTF_ORION_SUPERVISOR_READBACK")
        result=self._treatment.confirm_saved(self._saved)
        self._state="VERIFIED"
        return result
