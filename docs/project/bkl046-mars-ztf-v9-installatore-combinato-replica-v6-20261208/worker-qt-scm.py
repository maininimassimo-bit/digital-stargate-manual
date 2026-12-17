"""Dispatch exactly one protected fixture handoff through Windows SCM."""
from hashlib import sha256
from pathlib import Path
from time import monotonic_ns
import os
import sys
import re

from conferma import require, wire
from fonte_r4 import identity
from consegna_fixture import NONCE, PIN, read, replica_root, write_once
from emittente_fixture_scm import LAB, verify_service, serve_fixture

RUNTIME = Path("C:/Program Files/DSG-MARS-v12-Signer")
PYTHON = RUNTIME / "python/python.exe"
SCM = RUNTIME / "service_scm.py"
SCM_PIN = "853655965770c2c0ff58975bb31226d3b1488f8a89c1649ae793ff4a5b823332"


def launch_args(args):
    require(len(args) == 9, "ZTF_QT_SCM_LAUNCH_ARGUMENTS")
    nonce, service, request_sha256, *values = args
    require(NONCE.fullmatch(nonce) and service == "DSGZtfR3Op" + nonce and PIN.fullmatch(request_sha256),
            "ZTF_QT_SCM_LAUNCH_SCOPE")
    require(all(re.fullmatch(r"[0-9]{1,24}", value) for value in values), "ZTF_QT_SCM_LAUNCH_IDENTITIES")
    ids = tuple(map(int, values))
    return nonce, service, request_sha256, ids[:3], ids[3:]


def run(args):
    nonce, service, request_sha256, pending_id, output_id = launch_args(args)
    root = LAB / nonce
    output = replica_root(nonce) / "service-out"
    require(Path(__file__).parent == root and root.resolve(strict=True) == root and Path(sys.executable) == PYTHON,
            "ZTF_QT_SCM_PROTECTED_ENTRY")
    own = globals().get("SEALED_QT_SCM_WORKER")
    require(type(own) is bytes and own == Path(__file__).read_bytes(), "ZTF_QT_SCM_UNSEALED_ENTRY")
    scm_raw = SCM.read_bytes()
    require(sha256(scm_raw).hexdigest() == SCM_PIN, "ZTF_QT_SCM_DISPATCHER_PIN")
    dispatcher = {"__name__": "pinned_qt_scm", "__file__": str(SCM)}
    exec(compile(scm_raw, str(SCM), "exec"), dispatcher)
    dispatcher["NAME"] = service

    def prepare():
        verify_service(service, nonce)
        require(identity(output, directory=True) == output_id, "ZTF_QT_SCM_OUTPUT_SCOPE")
        attempt = read(nonce, request_sha256, pending_id)

        def work(stop):
            origin = monotonic_ns()
            timing = []

            def trace(phase, check, event):
                if len(timing) < 48:
                    timing.append([phase, check, event, (monotonic_ns() - origin) // 1_000_000])

            def ready():
                require(not stop.is_set(), "ZTF_QT_SCM_STOPPED")
                write_once(output / "ready.json", output_id, wire(dict(
                    nonce=nonce, service=service, issuerPid=os.getpid(), requestSha256=request_sha256,
                    mode=attempt["mode"])))
            try:
                require(not stop.is_set(), "ZTF_QT_SCM_STOPPED")
                result = serve_fixture(nonce, service, attempt["request"], ready, stop=stop, trace=trace)
                write_once(output / "terminal.json", output_id, wire(dict(
                    nonce=nonce, requestSha256=request_sha256, mode=attempt["mode"], outcome="SIGNED", result=result, timing=timing)))
            except BaseException as error:
                reason = str(error)
                write_once(output / "terminal.json", output_id, wire(dict(
                    nonce=nonce, requestSha256=request_sha256, mode=attempt["mode"], outcome="REFUSED",
                    errorType=type(error).__name__, reason=reason if re.fullmatch(r"[A-Z0-9_]{3,128}", reason) else None, timing=timing)))
                raise
            finally:
                stop.set()
        return work
    return dispatcher["dispatch"](prepare)


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1:]))
