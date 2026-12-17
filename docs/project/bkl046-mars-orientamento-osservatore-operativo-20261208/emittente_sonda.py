"""Compose the protected orientation issuer for one existing R4 attempt."""
from contextlib import ExitStack, contextmanager
from hashlib import file_digest, sha256
import json
from pathlib import Path
import subprocess

from canale_firmatario_sonda import serve_issuer
from canale_osservatore_sonda import ObserverChannel
from conferma import PIN, require
import os
from fonte_r4 import identity, open_record, record_identity
from pipe_locale import LocalPipe
from permessi_processo_sonda import permit_process_observation
from fonte_r4 import kernel
from sicurezza_canale_sonda import endpoint_attributes
from vault_dpapi import NODE, NODE_PIN
from vault_sonda import bind_service_probe_vault
from verifica import OPERATION


def _pinned(path, pin, maximum):
    require(PIN.fullmatch(pin), "ZTF_ISSUER_PIN")
    previous = identity(path)
    with open_record(path) as stream:
        raw = stream.read(maximum+1)
        require(0 < len(raw) <= maximum and previous == record_identity(os.fstat(stream.fileno())) == identity(path) and
                sha256(raw).hexdigest() == pin, "ZTF_ISSUER_PIN")
        return raw


@contextmanager
def issuer_bridge(script, script_sha256):
    script = Path(script)
    require(script.is_absolute() and script.resolve(strict=True) == script and
            script.name == "ponte-sonda.cjs" and PIN.fullmatch(script_sha256),
            "ZTF_ISSUER_BRIDGE_PATH")
    with open_record(NODE) as executable, open_record(script) as source:
        require(file_digest(executable, "sha256").hexdigest() == NODE_PIN and
                file_digest(source, "sha256").hexdigest() == script_sha256,
                "ZTF_ISSUER_BRIDGE_PIN")
        env = {name: os.environ[name] for name in ("SystemRoot", "WINDIR") if name in os.environ}
        process = subprocess.Popen([str(NODE), str(script), "--issuer"], stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
                                   creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            yield process
            require(process.wait(timeout=5) == 0 and not process.stderr.read(),
                    "ZTF_ISSUER_BRIDGE_EXIT")
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
            finally:
                process.stdout.close()
                process.stderr.close()


def _serve(*, authority, admitted, claim, configuration, observer, observer_address, issuer_address,
           observer_public, observer_sha256, grant_sha256, operator_public, blob_sha256, read_sealed,
           pipe_factory, bridge_factory, vault_factory, ready, seconds):
    require(admitted["operation"] == OPERATION and authority.read() == admitted and
            observer.session == authority.original.session and observer.pid != authority.original.pid and
            observer_address != issuer_address, "ZTF_ISSUER_SCOPE")
    observer.check()

    def live():
        return authority.read() == admitted

    with ExitStack() as stack:
        channel = stack.enter_context(ObserverChannel(observer_address, observer=observer, check=live))
        vault = vault_factory(scope=admitted, claim=claim, grant_sha256=grant_sha256,
            read_live=authority.read, request_observation=channel, observer_public=observer_public,
            observer_sha256=observer_sha256, read_sealed=read_sealed, blob_sha256=blob_sha256,
            operator_public=operator_public)
        bridge = stack.enter_context(bridge_factory())
        pipe = stack.enter_context(pipe_factory())
        pipe.begin_accept()
        require(live(), "ZTF_ISSUER_SCOPE")
        ready()
        serve_issuer(pipe, parent=authority.original, read_live=authority.read, admitted=admitted,
                     claim=claim, bridge=bridge, configuration=configuration, vault=vault, seconds=seconds)


def serve_service_attempt(*, authority, admitted, claim, configuration, observer,
                          observer_address, issuer_address, observer_public, observer_sha256,
                          grant_sha256, operator_public, blob, blob_sha256, bridge, bridge_sha256,
                          logon_sid, service_sid, ready, seconds):
    """Run only inside the protected restricted operator service."""
    blob = Path(blob)
    require(blob.is_absolute() and blob.resolve(strict=True) == blob and
            blob.parent == Path("C:/Program Files/DSG-MARS-v13-OperatorSigner/operator-vault") and
            blob.name == "key.dpapi", "ZTF_ISSUER_VAULT_PATH")

    @contextmanager
    def open_pipe():
        with endpoint_attributes(logon_sid=logon_sid, service_sid=service_sid, service_is_server=True) as attrs:
            with LocalPipe(issuer_address, attrs) as pipe:
                yield pipe

    with permit_process_observation(kernel.GetCurrentProcess(), logon_sid):
        _serve(authority=authority, admitted=admitted, claim=claim, configuration=configuration,
               observer=observer, observer_address=observer_address, issuer_address=issuer_address,
               observer_public=observer_public, observer_sha256=observer_sha256, grant_sha256=grant_sha256,
               operator_public=operator_public, blob_sha256=blob_sha256,
               read_sealed=lambda: _pinned(blob, blob_sha256, 2048), pipe_factory=open_pipe,
               bridge_factory=lambda: issuer_bridge(bridge, bridge_sha256),
               vault_factory=bind_service_probe_vault, ready=ready, seconds=seconds)
