from base64 import b64encode
import ctypes
from ctypes import wintypes
import json
from pathlib import Path
import subprocess
import sys
from time import monotonic
from uuid import uuid4

from terminale import TerminalExchange, digest, wire

STORE, NODE, HERE = map(Path, sys.argv[1:])
PIPE = "BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py"
ORION = "BKL046-MARS-ZTF-ricevuta-Orion-20261204/padre.py"
VERIFIER = "BKL046-MARS-ZTF-riscontro-terminale-M20-20261204/verifica.py"
PINS = ("5e05286da8fc0c27782b04a3c18153adadbee86e0f273ee30dd28a0598e06a2d",
        "dde119690be6b314fb39e14835834387a3c56a87d665be71af86697f89dcd102",
        "09cd6504a8cf95da87d07015c5ce1e82cf1aebe8f06d9d22068752cc356b265c")


def load(relative, pin, args):
    source = (STORE/relative).read_bytes()
    if digest(source)!=pin:
        raise ValueError(f"Pin differs for {relative}")
    namespace={"__name__":"archived_test_dependency"}
    prior=sys.argv
    try:
        sys.argv=[prior[0],*map(str,args)]
        exec(compile(source, relative, "exec"),namespace)
    finally:
        sys.argv=prior
    return namespace


def fixture(mode, local_pipe, orion_type, terminal):
    address=r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex
    win=ctypes.WinDLL("kernel32",use_last_error=True)
    get_peer=win.GetNamedPipeClientProcessId
    get_peer.argtypes=(wintypes.HANDLE,ctypes.POINTER(wintypes.ULONG))
    get_peer.restype=wintypes.BOOL
    local_session=wintypes.DWORD()
    if not win.ProcessIdToSessionId(win.GetCurrentProcessId(),ctypes.byref(local_session)) or local_session.value==0:
        raise ValueError("Interactive fixture session required")
    base=dict(operation=terminal["OPERATION"],request="terminal-fixture",
              reservation=str(uuid4()),session=local_session.value,
              nonce=uuid4().hex,descriptorSha256=digest(b"offline launcher fixture"))
    scope={**base,"field":"M20","invocation":"m20-fixture"}
    start=wire({**scope,"schema":"BKL046_ZTF_M20_CONTINUATION_START_V1","sequence":2,
                "orionProofSha256":digest(b"fixture Orion proof"),
                "treatmentSha256":digest(b"fixture Orion treatment"),
                "grantSha256":digest(b"fixture grant")})
    excerpt=b"SIMULATED explicit no atlas coverage"
    console=b"start\r\n"+excerpt+b"\r\nend\r\n"
    snapshots={"before":dict(bytes=b"fixture baseline",identity="before"),
                "after":dict(bytes=b"fixture baseline",identity="after"),
                "console":dict(bytes=console,identity="console")}
    facts={kind:dict(byteLength=len(row["bytes"]),sha256=digest(row["bytes"])) for kind,row in snapshots.items()}
    packet=b64encode(wire(dict(scope=scope,startSha256=digest(start),artifacts=facts))).decode("ascii")
    with local_pipe(address) as listener:
        listener.begin_accept()
        child=subprocess.Popen([str(NODE),str(HERE/"client.cjs"),address,packet,mode],stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            filetime,session=terminal["windows_identity"](child)
            if session!=local_session.value:
                raise ValueError("Session differs")
            connection=listener.accept(5)
            def same_peer(binding):
                pid=wintypes.ULONG()
                return (binding=={**base,"field":"Orion","invocation":"orion-fixture"} and
                        get_peer(connection.fileno(),ctypes.byref(pid)) and pid.value==child.pid and
                        child.poll() is None and terminal["windows_identity"](child)==(filetime,session))
            publication=orion_type(connection,binding={**base,"field":"Orion","invocation":"orion-fixture"},
                                   verify_peer=same_peer,verify_held=None,deadline=monotonic()+15)
            # Prior Orion and continuation are fixture inputs. The transport and peer are real.
            publication.accepted=True
            expected={**scope,"pid":child.pid,"processCreationFiletime":filetime,"atlasSha256":terminal["ATLAS"],
                      "channel":"R","stage":"POST_SPFC_BEFORE_MGC","inputSha256":digest(b"fixture"),
                      "continuationStartSha256":digest(start)}
            calls=[]
            def acquire(active,role,pin):
                if active!=expected or pin!=facts[role]:
                    raise ValueError("LOCAL_CUSTODY_REQUEST_DIFFERS")
                calls.append(role)
                return snapshots[role]
            review=dict(classification="EXPLICIT_NO_ATLAS_COVERAGE",consoleSha256=digest(console),
                        excerptSha256=digest(excerpt),offset=console.index(excerpt),length=len(excerpt))
            window={"startOrdinal":8,"endOrdinal":9}
            def review_console(active,interval,raw):
                if active!=expected or interval!=window or raw!=console:
                    raise ValueError("INDEPENDENT_WINDOW_DIFFERS")
                return None if mode=="noReview" else review
            def diagnostic(active,interval,proof,selected):
                return mode!="badReview" and active==expected and interval==window and proof==review and selected==excerpt
            def live(active):
                return active==expected and mode!="lostAdmission"
            exchange=TerminalExchange(publication,expected=expected,start_frame=start,live=live,acquire=acquire,
                review_console=review_console,verify_diagnostic=diagnostic,verify_terminal=terminal["verify_terminal"])
            try:
                result=exchange.run()
            except ValueError as exc:
                result=str(exc)
            try:
                exchange.run()
            except ValueError as exc:
                if str(exc)!="M20_TERMINAL_REPLAY":
                    raise
            else:
                raise ValueError("Replay accepted")
        finally:
            listener.close()
            try:
                out,err=child.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.communicate()
                raise
            if child.returncode:
                raise ValueError(err.decode("utf-8","replace"))
    accepted=dict(ok="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW",noReview="INCONCLUSIVE_MISSING_DIAGNOSTIC")
    fail=dict(foreignStart="M20_TERMINAL_CLAIM_SCOPE", foreignRequest="M20_TERMINAL_CLAIM_SCOPE",
              extraDiagnostic="M20_TERMINAL_CLAIM_SCOPE",lostAdmission="M20_TERMINAL_ADMISSION_LOST",
              wrongPin="LOCAL_CUSTODY_REQUEST_DIFFERS",badReview="M20_DIAGNOSTIC_REVIEW_UNVERIFIED")
    print_expected=accepted.get(mode,"")
    if result!=(accepted|fail)[mode] or out.decode("ascii").strip()!=print_expected:
        raise ValueError(f"Fixture {mode}: {result}; client: {out!r}")
    return dict(result=result,acknowledged=bool(print_expected),custodyReads=len(calls),replayRejected=True)


def main():
    namespace=load(PIPE,PINS[0],())
    orion=load(ORION,PINS[1],(STORE,NODE,HERE))
    terminal=load(VERIFIER,PINS[2],(STORE,HERE,HERE,HERE))
    names=("ok","noReview","foreignStart","foreignRequest","extraDiagnostic","lostAdmission","wrongPin","badReview")
    return dict(cases={name:fixture(name,namespace["LocalPipe"],orion["OrionPublication"],terminal) for name in names},
                realLocalMessagePipe=True, verifiedOriginalProcess=True, syntheticCustodyAndDiagnosis=True,
                simulatedPriorOrionAndConsent=True, nativeExecutions=0,admissionRequested=False,scientificClosures=0)


if __name__=="__main__":
    print(json.dumps(main(),indent=2,sort_keys=True))
