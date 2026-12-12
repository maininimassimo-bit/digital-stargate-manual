from base64 import b64encode
import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from time import monotonic
from uuid import uuid4

STORE, NODE, HERE = map(Path, sys.argv[1:])
PIPE_PIN = "5e05286da8fc0c27782b04a3c18153adadbee86e0f273ee30dd28a0598e06a2d"
ORION_PIN = "dde119690be6b314fb39e14835834387a3c56a87d665be71af86697f89dcd102"
CUSTODY_PIN = "23600f8d84ed9faae28a910b61d3ba3924eb3b7887c52c666b50dae56eb0dbc6"
CAUSE = "BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"


def digest(data):
    return sha256(data).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    if digest(raw)!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def wire(value):
    return json.dumps(value,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":")).encode("ascii")


class M20Continuation:
    def __init__(self, publication, invocation, permit):
        self.publication = publication
        self.invocation = invocation
        self.permit = permit
        self.used = False
        self.sent = False

    def send(self, artifacts):
        if self.used:
            raise ValueError("ZTF_M20_CONTINUATION_REPLAY")
        self.used = True
        orion = self.publication
        if not orion.accepted:
            raise ValueError("ZTF_M20_ORION_NOT_VERIFIED")
        if not self.invocation or self.invocation == orion.binding["invocation"]:
            raise ValueError("ZTF_M20_INVOCATION_DIFFERS")
        claim = {**orion.binding, "schema":"BKL046_ZTF_ORION_TREATMENT_CLAIM_V1"}
        for role, pin in artifacts.items():
            claim[role+"Sha256"]=pin["sha256"]
            claim[role+"Bytes"]=pin["byteLength"]
        proof = wire({**orion.binding,"schema":"BKL046_ZTF_ORION_TREATMENT_PROOF_V1",
                      "claimSha256":digest(wire(claim)),"treatmentSha256":artifacts["treatment"]["sha256"],
                      "treatmentBytes":artifacts["treatment"]["byteLength"],"comparedPixels":9461760,"wcsSamples":1089})
        scope = {**orion.binding, "field":"M20", "invocation":self.invocation, "sequence":2,
                 "orionProofSha256":digest(proof),"treatmentSha256":artifacts["treatment"]["sha256"]}

        def emit(packet):
            orion._peer()
            orion._time()
            if self.permit(scope) is not True:
                raise ValueError("ZTF_M20_QUALIFICATION_LOST")
            if not 0 < len(packet) <= 2048:
                raise ValueError("ZTF_M20_PACKET_BOUNDS")
            orion.connection.send_bytes(f"{len(packet):04x}".encode("ascii")+packet)

        grant=wire({**scope,"schema":"BKL046_ZTF_M20_CONTINUATION_GRANT_V1"})
        emit(grant)
        after_grant={**scope,"grantSha256":digest(grant)}
        ack=wire({**after_grant,"schema":"BKL046_ZTF_M20_CONTINUATION_READ_V1"})
        if orion._read()!=ack:
            raise ValueError("ZTF_M20_GRANT_READBACK_DIFFERS")
        emit(wire({**after_grant,"schema":"BKL046_ZTF_M20_CONTINUATION_START_V1"}))
        self.sent=True
        return True


def main():
    namespace={"__name__":"pinned_pipe"}
    source=read(STORE/"BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py",PIPE_PIN)
    exec(compile(source,"pinned-local-pipe","exec"),namespace)
    original={"__name__":"pinned_orion"}
    source=read(STORE/"BKL046-MARS-ZTF-ricevuta-Orion-20261204/padre.py",ORION_PIN)
    argv=sys.argv
    try:
        sys.argv=[argv[0],str(STORE),str(NODE),str(HERE)]
        exec(compile(source,"pinned-orion-transaction","exec"),original)
    finally:
        sys.argv=argv
    receipt=json.loads(read(STORE/"BKL046-MARS-ZTF-XISF-custodia-20261204/riscontro.json",CUSTODY_PIN))
    expected = {"baseline":{"sha256":digest(b"fixture-baseline"),"byteLength":37852500},
                "model":{"sha256":digest(b"fixture-model"),"byteLength":37852500},
                "treatment":{"sha256":receipt["Orion"]["treatmentSha256"],"byteLength":37852500}}
    get_peer=ctypes.WinDLL("kernel32",use_last_error=True).GetNamedPipeClientProcessId
    get_peer.argtypes=(wintypes.HANDLE,ctypes.POINTER(wintypes.ULONG))
    get_peer.restype=wintypes.BOOL
    cases={}
    for mode in ("success","early","notQualified","lostAfterGrant","wrongGrantAck","noGrantAck","changedStart","changedGrant"):
        address=r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex
        binding=dict(operation=CAUSE,reservation=str(uuid4()),request="request-fixture",invocation="orion-fixture",
                     session=1,field="Orion",nonce=uuid4().hex,descriptorSha256=digest(b"fixture-descriptor"))
        env=b64encode(wire(dict(binding=binding,invocation="m20-fixture",artifacts=expected))).decode("ascii")
        emitted=[]
        with namespace["LocalPipe"](address) as listener:
            listener.begin_accept()
            process=subprocess.Popen([str(NODE),str(HERE/"client.cjs"),address,env,mode],
                                     stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                connection=listener.accept(5)
                class Transport:
                    def __getattr__(self, name):
                        return getattr(connection,name)
                    def send_bytes(self, frame):
                        packet=json.loads(frame[4:])
                        schema=packet["schema"]
                        emitted.append(schema)
                        if ((mode=="changedStart" and schema.endswith("CONTINUATION_START_V1")) or
                                (mode=="changedGrant" and schema.endswith("CONTINUATION_GRANT_V1"))):
                            packet["treatmentSha256"]="0"*64
                            payload=wire(packet)
                            frame=f"{len(payload):04x}".encode("ascii")+payload
                        connection.send_bytes(frame)
                def peer(active):
                    pid=wintypes.ULONG()
                    return (active == binding and get_peer(connection.fileno(),ctypes.byref(pid)) and pid.value==process.pid and
                            process.poll() is None)
                def permit(scope):
                    return (scope["invocation"]=="m20-fixture" and mode!="notQualified" and not
                            (mode=="lostAfterGrant" and any(item.endswith("CONTINUATION_GRANT_V1") for item in emitted)))

                publication=original["OrionPublication"](Transport(),binding=binding,verify_peer=peer,
                    verify_held=lambda _,__:receipt["Orion"],deadline=monotonic()+8)
                continuation=M20Continuation(publication,"m20-fixture",permit)
                try:
                    if mode!="early":
                        publication.accept(expected)
                    continuation.send(expected)
                except (ValueError,OSError) as exc:
                    if mode=="success":
                        raise
                try:
                    continuation.send(expected)
                except ValueError as exc:
                    if str(exc)!="ZTF_M20_CONTINUATION_REPLAY":
                        raise
                else:
                    raise RuntimeError("Repeated continuation")
            finally:
                listener.close()
                try:
                    out, _=process.communicate(timeout=4)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.communicate(timeout=4)
                    raise
            client_started=b"M20_START_CONFIRMED" in out
            if (mode=="success") != client_started:
                raise ValueError(f"Incorrect client continuation: {mode}")
            if continuation.sent != (mode in ("success","changedStart")):
                raise ValueError(f"Incorrect server continuation: {mode}")
            cases[mode]={"orionAccepted":publication.accepted,"startFrameEmitted":continuation.sent,
                         "clientAccepted":client_started}
    return dict(schema="BKL046_MARS_ZTF_M20_PIPE_CONTINUATION_FIXTURE_V1",cases=cases,originalKernelPidMatched=True,
                replayRejected=True,previousOrionProtocolSha256=ORION_PIN,previousCustodyProofSha256=CUSTODY_PIN,
                files={name:digest((HERE/name).read_bytes()) for name in ("continua.js","client.cjs","consenso.py")},
                nativeExecutions=0,admissionRequested=False,scientificClosures=0)


if __name__=="__main__":
    print(json.dumps(main(),indent=2,sort_keys=True))