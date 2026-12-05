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


class OrionPublication:
    def __init__(self, connection, *, binding, verify_peer, verify_held, deadline):
        self.connection = connection
        self.binding = dict(binding)
        self.verify_peer = verify_peer
        self.verify_held = verify_held
        self.deadline = deadline
        self.used = False
        self.accepted = False

    def _time(self):
        left = min(self.deadline-monotonic(),5)
        if left <= 0:
            raise TimeoutError("ZTF_ORION_RECEIPT_TIMEOUT")
        return left

    def _peer(self):
        if self.verify_peer(self.binding) is not True:
            raise ValueError("ZTF_ORION_PEER_UNVERIFIED")

    def _read(self):
        self._peer()
        if not self.connection.poll(self._time()):
            raise TimeoutError("ZTF_ORION_RECEIPT_TIMEOUT")
        payload = self.connection.recv_bytes(4096)
        self._peer()
        return payload

    def accept(self, expected):
        if self.used:
            raise ValueError("ZTF_ORION_RECEIPT_REPLAY")
        self.used = True
        claim = self._read()
        candidate = {**self.binding,"schema":"BKL046_ZTF_ORION_TREATMENT_CLAIM_V1"}
        for role in ("baseline","model","treatment"):
            pin = expected[role]
            candidate[role+"Sha256"]=pin["sha256"]
            candidate[role+"Bytes"]=pin["byteLength"]
        if claim != wire(candidate):
            raise ValueError("ZTF_ORION_CLAIM_DIFFERS")
        proof = self.verify_held(self.binding, expected)
        if (proof.get("treatmentSha256") != expected["treatment"]["sha256"] or
                proof.get("pixels") != 9461760 or proof.get("gridSamples") != 1089):
            raise ValueError("ZTF_ORION_CUSTODY_PROOF_DIFFERS")
        self._peer()
        payload = wire({**self.binding,"schema":"BKL046_ZTF_ORION_TREATMENT_PROOF_V1",
                        "claimSha256":digest(claim),"treatmentSha256":expected["treatment"]["sha256"],
                        "treatmentBytes":expected["treatment"]["byteLength"],"comparedPixels":9461760,"wcsSamples":1089})
        self._time()
        if not 0 < len(payload) <= 2048:
            raise ValueError("ZTF_ORION_PROOF_BOUNDS")
        self.connection.send_bytes(f"{len(payload):04x}".encode("ascii")+payload)
        wanted = wire({**self.binding,"schema":"BKL046_ZTF_ORION_TREATMENT_PROOF_READ_V1",
                       "proofSha256":digest(payload),"treatmentSha256":expected["treatment"]["sha256"]})
        if self._read() != wanted:
            raise ValueError("ZTF_ORION_PROOF_READ_DIFFERS")
        self._peer()
        self.accepted = True
        return True


def main():
    namespace={"__name__":"pinned_pipe"}
    pipe_source=read(STORE/"BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py",PIPE_PIN)
    exec(compile(pipe_source,"pinned-local-pipe","exec"),namespace)
    receipt=json.loads(read(STORE/"BKL046-MARS-ZTF-XISF-custodia-20261204/riscontro.json",CUSTODY_PIN))
    model_pin=digest(b"fixture-model")
    baseline_pin=digest(b"fixture-baseline")
    expected = {"baseline":{"sha256":baseline_pin,"byteLength":37852500},
                "model":{"sha256":model_pin,"byteLength":37852500},
                "treatment":{"sha256":receipt["Orion"]["treatmentSha256"],"byteLength":37852500}}
    get_peer=ctypes.WinDLL("kernel32",use_last_error=True).GetNamedPipeClientProcessId
    get_peer.argtypes=(wintypes.HANDLE,ctypes.POINTER(wintypes.ULONG))
    get_peer.restype=wintypes.BOOL
    cases={}
    for mode in ("success","foreignClaim","badHeldProof","badProof","badAck","noAck","lostOriginal"):
        address=r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex
        binding=dict(operation=CAUSE,reservation=str(uuid4()),request="request-fixture",invocation="orion-fixture",
                     session=1,field="Orion",nonce=uuid4().hex,descriptorSha256=digest(b"fixture-descriptor"))
        client_binding={**binding,"request":"foreign"} if mode=="foreignClaim" else binding
        envelope=b64encode(wire(dict(binding=client_binding,artifacts=expected))).decode("ascii")
        verify_calls=[]
        with namespace["LocalPipe"](address) as listener:
            listener.begin_accept()
            process=subprocess.Popen([str(NODE),str(HERE/"client.cjs"),address,envelope,mode],
                                     stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                connection=listener.accept(5)

                def peer(active):
                    pid=wintypes.ULONG()
                    return (active == binding and get_peer(connection.fileno(),ctypes.byref(pid)) and pid.value==process.pid and
                            process.poll() is None and not (mode=="lostOriginal" and verify_calls))

                def held(active,pins):
                    if active != binding or pins != expected:
                        raise ValueError("Fixture custody call differs")
                    verify_calls.append(True)
                    return {**receipt["Orion"],"pixels":0} if mode=="badHeldProof" else receipt["Orion"]

                class CorruptTransport:
                    def __getattr__(self, attribute):
                        return getattr(connection,attribute)
                    def send_bytes(self, frame):
                        value=json.loads(frame[4:])
                        value["claimSha256"]="0"*64
                        payload=wire(value)
                        connection.send_bytes(f"{len(payload):04x}".encode("ascii")+payload)

                transport = CorruptTransport() if mode=="badProof" else connection
                decision=OrionPublication(transport,binding=binding,verify_peer=peer,verify_held=held,
                                          deadline=monotonic()+8)
                try:
                    decision.accept(expected)
                    result="VERIFIED"
                except (ValueError,OSError) as exc:
                    result=str(exc)
                if decision.accepted != (mode=="success"):
                    raise ValueError(f"Unexpected publication decision: {mode} {result}")
                try:
                    decision.accept(expected)
                except ValueError as exc:
                    if str(exc)!="ZTF_ORION_RECEIPT_REPLAY":
                        raise
                else:
                    raise ValueError("Replay accepted")
                if mode=="foreignClaim" and verify_calls:
                    raise ValueError("Foreign claim read custody")
                if mode=="success" and (len(verify_calls)!=1 or result!="VERIFIED"):
                    raise ValueError("Valid request did not reach custody exactly once")
                cases[mode]={"accepted":decision.accepted,"custodyCalls":len(verify_calls)}
            finally:
                listener.close()
                if process.poll() is None:
                    try:
                        process.communicate(timeout=4)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.communicate(timeout=4)
    return dict(schema="BKL046_MARS_ZTF_ORION_PIPE_RECEIPT_FIXTURE_V1",cases=cases,originalKernelPidMatched=True,
                fixtureCustodyResultSha256=CUSTODY_PIN,transportSourceSha256=PIPE_PIN,replayRejected=True,
                sourcePins={name:digest((HERE/name).read_bytes()) for name in ('ricevuta.js','padre.py','client.cjs')},
                nativeExecutions=0,admissionRequested=False,scientificClosures=0)


if __name__=="__main__":
    print(json.dumps(main(),indent=2,sort_keys=True))