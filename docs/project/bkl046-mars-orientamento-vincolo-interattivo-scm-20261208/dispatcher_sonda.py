"""Service entry for one protected MARS/ZTF orientation request."""
from base64 import b64decode
from hashlib import file_digest, sha1, sha256
import json
import os
from pathlib import Path
import struct
import subprocess

from conferma import PIN, require, wire
from consegna_scm import read_pending
from emittente_sonda import _pinned, serve_service_attempt
from fonte_r4 import from_pairs, identity, open_record, record_identity
from ingresso_servizio import bind_request, consume_once
from preflight_autorita import verify_signed_configuration
from permessi_sonda import ProbeAuthority
from vault_dpapi import NODE, NODE_PIN, primitives, service_token

SERVICE = "DSGMarsV13Operator"
ROOT = Path("C:/Program Files/DSG-MARS-v13-OperatorSigner")
STATE = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state")
SCM = Path("C:/Program Files/DSG-MARS-v12-Signer/service_scm.py")
SCM_SHA = "853655965770c2c0ff58975bb31226d3b1488f8a89c1649ae793ff4a5b823332"
PLAN_KEYS = {"schema", "configuration", "workBase", "consumptionIdentity", "observerPublic",
             "observerSha256", "blobSha256", "bridgeSha256", "logonSid", "seconds", "interactivePlanSha256", "interactiveLauncherSha256"}
PLAN_SCHEMA = "ZTF_ORIENTATION_SCM_PLAN_V1"


def _valid_service():
    _, reality, _ = primitives()
    service_token(SERVICE, reality)


def _service_sid():
    raw = sha1(SERVICE.upper().encode("utf-16le")).digest()
    return "S-1-5-80-" + "-".join(map(str, struct.unpack("<5I", raw)))


def _object(raw, keys):
    body = json.loads(raw, object_pairs_hook=from_pairs)
    require(type(body) is dict and set(body) == keys and wire(body) == raw, "ZTF_SCM_PLAN_FORMAT")
    return body


def parse_service_plan(raw):
    plan = _object(raw, PLAN_KEYS)
    pins = ("blobSha256","bridgeSha256","observerSha256","interactivePlanSha256","interactiveLauncherSha256")
    require(plan["schema"] == PLAN_SCHEMA and all(isinstance(plan[name],str) and PIN.fullmatch(plan[name])
            for name in pins) and type(plan["seconds"]) is int and 0<plan["seconds"]<=120 and
            type(plan["configuration"]) is dict and type(plan["consumptionIdentity"]) is list and
            len(plan["consumptionIdentity"])==3 and all(type(value) is int and value>=0
            for value in plan["consumptionIdentity"]), "ZTF_SCM_ORIENTATION_PLAN")
    return plan

def _request_bytes(path):
    previous = identity(path)
    with open_record(path) as stream:
        import os
        raw = stream.read(8193)
        require(0 < len(raw) <= 8192 and previous == identity(path) ==
                record_identity(os.fstat(stream.fileno())), "ZTF_SCM_REQUEST_READBACK")
        return raw


class RunningAuthority:
    def __init__(self, authority, stop):
        self._authority, self._stop = authority, stop
        self.original = authority.original

    def read(self):
        require(not self._stop.is_set(), "ZTF_SCM_ORIENTATION_STOPPED")
        return self._authority.read()


def _run_attempt(*, raw, plan, state, consumption, bridge, stop, ready,
                 verify_configuration, verify_join, serve):
    configuration = plan["configuration"]
    require(not stop.is_set() and type(plan["seconds"]) is int and 0 < plan["seconds"] <= 120 and
            verify_configuration(configuration) is True, "ZTF_SCM_ORIENTATION_PREFLIGHT")
    grant = sha256(b64decode(configuration["ownerRaw"], validate=True)).hexdigest()
    trust = json.loads(b64decode(configuration["trustRaw"], validate=True), object_pairs_hook=from_pairs)
    raw = raw(configuration) if callable(raw) else raw
    with bind_request(raw, state=state, work_base=plan["workBase"],
                      subject_sha256=configuration["subjectSha256"], grant_sha256=grant) as facts:
        authority, admitted, claim, observer, req = facts
        live = RunningAuthority(authority, stop)
        require(req["logonSid"] == plan["logonSid"] and live.read() == admitted, "ZTF_SCM_ORIENTATION_LOGON")
        require(verify_join(configuration, live, claim) is True and live.read() == admitted,
                "ZTF_SCM_ORIENTATION_CLAIM")
        consume_once(consumption, tuple(plan["consumptionIdentity"]), raw=raw, admitted=admitted,
                     claim=claim, grant_sha256=grant)
        require(live.read() == admitted, "ZTF_SCM_ORIENTATION_SCOPE")
        serve(authority=live, admitted=admitted, claim=claim, configuration=configuration,
              observer=observer, observer_address=req["observerAddress"], issuer_address=req["issuerAddress"],
              observer_public=plan["observerPublic"], observer_sha256=plan["observerSha256"],
              grant_sha256=grant, operator_public=trust["operator"], blob=ROOT/"operator-vault/key.dpapi",
              blob_sha256=plan["blobSha256"], bridge=bridge, bridge_sha256=plan["bridgeSha256"],
              logon_sid=plan["logonSid"], service_sid=_service_sid(), ready=ready, seconds=plan["seconds"])


def join_before_consumption(bridge, configuration, authority, claim):
    env = {name: os.environ[name] for name in ("SystemRoot", "WINDIR") if name in os.environ}
    with subprocess.Popen([str(NODE), str(bridge)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, env=env, creationflags=subprocess.CREATE_NO_WINDOW) as child:
        try:
            verifier = ProbeAuthority(child, configuration, read_live=authority.read,
                                      read_prepared=None, read_close=None, read_exit=None, fetch_packet=None)
            require(verifier.join(claim) is True and verifier.shutdown() is True,
                    "ZTF_SCM_ORIENTATION_CLAIM")
            require(child.wait(timeout=5) == 0 and not child.stderr.read(), "ZTF_SCM_ORIENTATION_JOIN_EXIT")
            return True
        finally:
            child.stdin.close()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=5)

def workload(stop, plan_pin):
    """The protected dispatcher calls this under the restricted service token."""
    _valid_service()
    require(not stop.is_set(), "ZTF_SCM_ORIENTATION_STOPPED")
    root = ROOT/"orientation"
    require(root.resolve(strict=True) == root and PIN.fullmatch(plan_pin), "ZTF_SCM_ORIENTATION_ROOT")
    plan = parse_service_plan(_pinned(root/"plan.json", plan_pin, 65536))
    bridge = root/"probe/ponte-sonda.cjs"
    def ready():
        require(not stop.is_set(), "ZTF_SCM_ORIENTATION_STOPPED")

    with open_record(NODE) as executable, open_record(bridge) as script:
        require(file_digest(executable, "sha256").hexdigest() == NODE_PIN and
                file_digest(script, "sha256").hexdigest() == plan["bridgeSha256"],
                "ZTF_SCM_ORIENTATION_RUNTIME")
        _run_attempt(raw=lambda config: read_pending(config, root/"pending", _request_bytes),
                     plan=plan, state=STATE, consumption=root/"consumed", bridge=bridge,
                     stop=stop, ready=ready,
                     verify_configuration=lambda config: verify_signed_configuration(NODE, bridge, config),
                     verify_join=lambda config, live, claim: join_before_consumption(bridge, config, live, claim),
                     serve=serve_service_attempt)
    stop.set()


def run_service(plan_pin):
    namespace = {"__name__": "pinned_orientation_scm", "__file__": str(SCM)}
    raw = _pinned(SCM, SCM_SHA, 32768)
    exec(compile(raw, str(SCM), "exec"), namespace)
    namespace["NAME"] = SERVICE
    return namespace["dispatch"](lambda: lambda stop: workload(stop, plan_pin))


if __name__ == "__main__":
    import sys
    require(len(sys.argv) == 2 and PIN.fullmatch(sys.argv[1]), "ZTF_SCM_ORIENTATION_ARGUMENT")
    raise SystemExit(run_service(sys.argv[1]))
