"""Connect the two-stage verifier to a mailbox under an already admitted R4 parent."""
from hashlib import sha256
from pathlib import Path
import sys

BASE=Path(__file__).parent.parent
CHAIN=BASE/"BKL046-MARS-DECam-sequenza-v1"
WIRE=BASE/"BKL046-MARS-DECam-trasporto-R4-v1"
PINS={
    CHAIN/"sequenza.py":"1b901fb0016574f5b145d54862f572eab06ddee82e083ad43e76ecd4ac988aac",
    WIRE/"canale_r4.py":"657cbbc1d8cf44db41bd7a615c1727ae3b98892952d3ce1d5981a8e599b2a7df",
    WIRE/"trasporto.py":"c9ce5c99115285f445029dc891b9b978b31f568aadeff3112cde34e200c766cf",
    WIRE/"r4_live.py":"187ac574288cce7717917143e510df6da805309630f2f04fc2e03fa33d260368",
}
for path,pin in PINS.items():
    if sha256(path.read_bytes()).hexdigest()!=pin:
        raise ValueError("DECAM_INTEGRATION_MODULE_PIN:"+path.name)
sys.path[:0]=[str(CHAIN),str(WIRE)]
from canale_r4 import OPERATION, bind_mailbox, observe_canonical
from sequenza import DecamSequence

DESCRIPTOR_SHA256="87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32"

def scope_for_sequence(scope,request):
    if scope["operation"]!=OPERATION or type(request) is not str or not request:
        raise ValueError("DECAM_INTEGRATION_SCOPE")
    return {**{k:scope[k] for k in ("operation","reservation","session")},"request":request}

def execute_mailbox(mailbox,*,scope,request,slots,spectral,assert_custody,seconds=30):
    """Apply the data-quality sequence to authenticated artifacts from the bound mailbox."""
    frozen=scope_for_sequence(scope,request)
    slots=dict(slots)
    if mailbox.base!={"nonce":scope["nonce"],"descriptorSha256":DESCRIPTOR_SHA256}:
        raise ValueError("DECAM_INTEGRATION_DESCRIPTOR")
    if set(slots)!={"Orion","M20"} or not callable(assert_custody):
        raise ValueError("DECAM_INTEGRATION_BINDINGS")
    def live(candidate):
        if dict(candidate)!=frozen:
            return False
        field="Orion" if mailbox.sequence<1 else "M20"
        return mailbox.live({**frozen,"field":field,"invocation":slots[field]})
    attempt=DecamSequence()
    return attempt.execute(session_scope=frozen,invocations=slots,spectral=spectral,
                            acquire=lambda stage:mailbox.acquire(stage,seconds=seconds),
                            assert_live=live,assert_custody=assert_custody)

def execute_existing(directory,*,scope,ack,grant,guardian_pid,operator_pid,request,slots,
                     spectral,authenticate,read_artifact,assert_custody,seconds=30):
    """Produce a diagnostic result while observing an existing R4 grant."""
    with observe_canonical(directory,scope=scope,ack=ack,grant=grant,
                           guardian_pid=guardian_pid,operator_pid=operator_pid,
                           request=request,slots=slots,descriptor_sha256=DESCRIPTOR_SHA256,
                           authenticate=authenticate,read_artifact=read_artifact) as mailbox:
        return execute_mailbox(mailbox,scope=scope,request=request,slots=slots,spectral=spectral,
                               assert_custody=assert_custody,seconds=seconds)