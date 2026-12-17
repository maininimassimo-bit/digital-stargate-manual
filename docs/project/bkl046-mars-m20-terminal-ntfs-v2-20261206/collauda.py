from base64 import b64encode
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
import json
import tempfile
from pathlib import Path
import subprocess
import sys
from time import monotonic
from uuid import uuid4

exchange_code = __import__("runpy").run_path(str(Path(__file__).with_name("terminale.py")))
TerminalExchange, digest, wire = (exchange_code[key] for key in ("TerminalExchange", "digest", "wire"))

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


def local_module(relative, expected):
    path = HERE.parent / relative
    if digest(path.read_bytes()) != expected:
        raise ValueError(f"Local fixture input differs: {path.name}")
    return __import__("runpy").run_path(str(path))


@contextmanager
def retained(scope, captures, implementation, safe, api):
    with tempfile.TemporaryDirectory(prefix="replica-", dir=HERE) as folder:
        root = Path(folder) / scope["reservation"]
        root.mkdir()
        roles = {"before": "calibratedImage", "after": "afterSnapshot", "console": "console"}
        paths = {role: root / ("stage-2-" + implementation["ARTIFACTS"][name][0]) for role, name in roles.items()}
        for role, path in paths.items():
            path.write_bytes(captures[role])
        ids = {roles[role]: implementation["identity"](path) for role, path in paths.items()}
        witness = subprocess.Popen([sys.executable, "-I", "-S", "-B", "-c", "import sys; sys.stdin.buffer.read(1)"],
                                   stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
        binding = {key: scope[key] for key in ("operation", "request", "reservation", "session")}
        owner = None
        try:
            owner = implementation["HeldArtifacts"](root, scope=binding,
                invocations={"Orion":"orion-fixture","M20":scope["invocation"]}, safe_path=safe, api=api,
                assert_live=lambda _: witness.poll() is None, attested_identity=lambda _scope, name, *_pins: ids[name])
            output = {}
            for role, name in roles.items():
                raw = captures[role]
                data = owner.read(scope, name, len(raw), digest(raw))
                pin = owner.stage_pin(scope, name)
                output[role] = dict(bytes=data, identity=ids[name], pin=pin)
            def refresh(role):
                return {**output[role], "pin": owner.stage_pin(scope, roles[role])}
            yield output, refresh
        finally:
            witness.stdin.close()
            witness.wait(timeout=10)
            if owner is not None:
                owner.release_original(lambda tested: tested==binding and witness.returncode==0)


def fixture(mode, local_pipe, orion_type, terminal, implementation, safe, api):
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
    captures = {"before": b"fixture baseline", "after": b"fixture baseline", "console": console}
    with retained(scope,captures,implementation,safe,api) as (snapshots, refresh), local_pipe(address) as listener:
        facts = {role: data["pin"] for role, data in snapshots.items()}
        packet = b64encode(wire(dict(scope=scope,startSha256=digest(start),artifacts=facts))).decode("ascii")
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
                return refresh("before" if mode=="heldAlias" and role=="after" else role)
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
                                review_console=review_console,verify_diagnostic=diagnostic,verify_terminal=terminal["verify_terminal"],
                baseline_pin=facts["before"])
            try:
                result=exchange.run()
                if mode=="ok":
                    config = dict(closeScope={**scope, "bindingSha256":digest(b"fixture close scope")},
                                  originalProcess=dict(pid=child.pid,session=session,creationFiletime=str(filetime)),
                                  invocation=scope["invocation"])
                    read = subprocess.run([str(NODE),str(HERE/"prova-lettore.cjs")],
                        input=wire(dict(packet=exchange.transcript.decode("ascii"), config=config)), capture_output=True,
                        timeout=5, creationflags=subprocess.CREATE_NO_WINDOW)
                    if read.returncode!=0 or read.stdout.strip()!=b"READER_OK":
                        raise ValueError(read.stderr.decode("utf-8","replace"))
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
                            wrongAfterDigest="LOCAL_CUSTODY_REQUEST_DIFFERS",badReview="M20_DIAGNOSTIC_REVIEW_UNVERIFIED",
              aliasOnWire="M20_TERMINAL_CLAIM_ALIAS",foreignBaseline="M20_TERMINAL_BASELINE_PIN",
              heldAlias="M20_TERMINAL_HELD_PIN:after",olderSchema="M20_TERMINAL_CLAIM_SCOPE")
    print_expected=accepted.get(mode,"")
    if result!=(accepted|fail)[mode] or out.decode("ascii").strip()!=print_expected:
        raise ValueError(f"Fixture {mode}: {result}; client: {out!r}")
    return dict(result=result,acknowledged=bool(print_expected),custodyReads=len(calls),replayRejected=True)


def main():
    namespace=load(PIPE,PINS[0],())
    orion=load(ORION,PINS[1],(STORE,NODE,HERE))
    terminal=load(VERIFIER,PINS[2],(STORE,HERE,HERE,HERE))
    names=("ok","noReview","foreignStart","foreignRequest","extraDiagnostic","lostAdmission","wrongAfterDigest","badReview",
           "aliasOnWire","foreignBaseline","heldAlias","olderSchema")
    impl = local_module("BKL046-MARS-ZTF-Pin-Custodia-NTFS-20261206/custodia_ztf.py",
                       "d4e34a1738a99cd7859d3da291a59237e736de6fbd79edf28e02df985446b8ea")
    lock = local_module("BKL046-MARS-DECam-Gaia-custodia-v1/custodia_gaia.py",
                       "8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d")
    safe, api = lock["load_windows_io"](HERE.parent/"BKL051-F06-bootstrap-compose-v1/package")
    return dict(cases={name:fixture(name,namespace["LocalPipe"],orion["OrionPublication"],terminal,impl,safe,api) for name in names},
                realLocalMessagePipe=True, verifiedOriginalProcess=True, realNtfsCustody=True,diagnosisSimulated=True,
                simulatedPriorOrionAndConsent=True, nativeExecutions=0,admissionRequested=False,scientificClosures=0)


if __name__=="__main__":
    print(json.dumps(main(),indent=2,sort_keys=True))
