"""Build the producer continuation only when the verified sequence requests M20."""
from hashlib import sha256
import json
from types import MappingProxyType

class ParentAcceptance:
    def __init__(self,*,scope,nonce,descriptor_sha256,slots,authenticate,publish):
        self._scope=dict(scope,nonce=nonce,descriptorSha256=descriptor_sha256)
        self._slots=dict(slots)
        self._authenticate=authenticate
        self._publish=publish
        self._orion_reply=None
        self._used=False

    def authenticate_reply(self,slot,raw):
        expected={k:self._scope[k] for k in ("operation","reservation","session","request")}
        field=slot["field"]
        if field not in self._slots or type(slot.get("session")) is not int or dict(slot)!={**expected,"field":field,"invocation":self._slots[field]}:
            raise ValueError("DECAM_PARENT_ACCEPTANCE_SCOPE")
        if self._authenticate(slot,raw) is not True:
            return False
        if field=="Orion":
            if self._orion_reply is not None:
                raise ValueError("DECAM_PARENT_ACCEPTANCE_REPLAY")
            self._orion_reply=sha256(raw).hexdigest()
        return True

    def acquire(self,slot,mailbox,*,seconds):
        if slot["field"]=="M20":
            if mailbox.sequence!=1 or self._orion_reply is None or self._used:
                raise ValueError("DECAM_PARENT_ACCEPTANCE_ORDER")
            if mailbox.live(slot) is not True:
                raise ValueError("DECAM_PARENT_ACCEPTANCE_ADMISSION")
            self._used=True
            packet=dict(self._scope,replySha256=self._orion_reply,decision="MODEL_REVIEWED",stage=1,nextStage=2)
            if self._publish(MappingProxyType(packet)) is not True:
                raise ValueError("DECAM_PARENT_ACCEPTANCE_PUBLICATION")
        return mailbox.acquire(slot,seconds=seconds)

    def reports(self):
        return {"firstReplyAuthenticated":self._orion_reply is not None,"continuationAttempted":self._used}