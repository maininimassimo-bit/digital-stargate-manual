"""Serve one bounded pair of DECam operator permits over the local Win32 pipe."""

from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import re
from time import time_ns


ROOT = Path(__file__).resolve().parent
PIPE = ROOT.parent / "BKL046-MARS-DECam-Ordine-Avvio-SCM-20261210/broker_mandati.py"
TOKEN = ROOT.parent / "BKL046-MARS-DECam-Token-Operatore-V4-20261210/token_operatore.py"
IDENTITY = Path("O:/BKL046-MARS-roundtrip-padre-figlio-v1/identita.py")
OPERATION = "BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001"
ACTIONS = ("START_NATIVE", "CLOSE_NATURAL")
HASH = re.compile(r"[a-f0-9]{64}")
SHORT = re.compile(r"[a-f0-9]{32}")
UUID = re.compile(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}")
COMMON = {"action", "operation", "reservation", "session", "slot", "bindingSha256"}
CLOSE = {"request", "nonce", "descriptorSha256", "terminalSha256", "frameSha256",
         "pid", "hwnd", "creationFiletime"}
LEASE_PINS = ("currentSha256", "r4ManifestSha256", "activeSha256", "originalSha256")


def load(path, digest):
    source = path.read_bytes()
    if sha256(source).hexdigest() != digest:
        raise ValueError(f"Fixed dependency differs: {path.name}")
    scope = {"__name__": "pinned_dependency", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), scope)
    return scope


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def bounded_int(value, limit):
    return type(value) is int and 0 < value <= limit


def checked_scope(scope):
    need(set(scope) == {"operation", "reservation", "session", "slot", "request", "nonce",
                       "descriptorSha256", "originalParentPid", "currentSha256", "r4ManifestSha256"},
         "DECAM_BROKER_SCOPE")
    need(scope["operation"] == OPERATION and scope["slot"] == 221
         and bounded_int(scope["session"], 0xffffffff) and bounded_int(scope["originalParentPid"], 0xffffffff)
         and isinstance(scope["request"], str) and 0 < len(scope["request"]) <= 128
         and matches(UUID, scope["reservation"]) and matches(SHORT, scope["nonce"])
         and all(matches(HASH, scope[key]) for key in ("descriptorSha256", "currentSha256", "r4ManifestSha256")),
         "DECAM_BROKER_SCOPE")
    return dict(scope)


def decode_request(raw, action, scope, binding):
    request = json.loads(raw)
    need(isinstance(request, dict) and canonical(request) == raw, "DECAM_BROKER_CANONICAL_REQUEST")
    extra = {"entrySha256"} if action == ACTIONS[0] else CLOSE
    need(set(request) == COMMON | extra and request["action"] == action
         and all(request[key] == scope[key] for key in ("operation", "reservation", "session", "slot"))
         and type(request["session"]) is int and type(request["slot"]) is int
         and matches(HASH, request["bindingSha256"]), "DECAM_BROKER_REQUEST_SCOPE")
    if action == ACTIONS[0]:
        need(matches(HASH, request["entrySha256"]), "DECAM_BROKER_START_PROOF")
    else:
        need(request["bindingSha256"] == binding
             and all(request[key] == scope[key] for key in ("request", "nonce", "descriptorSha256"))
             and all(matches(HASH, request[key]) for key in ("terminalSha256", "frameSha256"))
             and bounded_int(request["pid"], 0xffffffff) and bounded_int(request["hwnd"], (1 << 64) - 1)
             and isinstance(request["creationFiletime"], str)
             and re.fullmatch(r"[1-9][0-9]{0,19}", request["creationFiletime"])
             and int(request["creationFiletime"]) < 1 << 64, "DECAM_BROKER_CLOSE_PROOF")
    return request


def lease_identity(lease, scope):
    need(all(lease[key] == scope[key] for key in (
        "operation", "reservation", "session", "originalParentPid", "currentSha256", "r4ManifestSha256"
    )) and all(matches(HASH, lease[key]) for key in LEASE_PINS), "DECAM_BROKER_LEASE_SCOPE")
    return tuple(lease[key] for key in LEASE_PINS)


def serve_bound(*, enrollment_nonce, expires_ms, service_sid, operator_sid, bridge_pid,
                scope, verify_bridge, verify_service, read_lease, issue, ready, confirmed, fixture=False):
    pipe = load(PIPE, "be093b4d00cff949f26281183e6e6bc0697c63b1cf5e64e712bd5e25b717bf98")
    scope = checked_scope(scope)
    need(matches(SHORT, enrollment_nonce) and type(expires_ms) is int and bounded_int(bridge_pid, 0xffffffff),
         "DECAM_BROKER_ENROLLMENT")
    endpoint = pipe["address"] + ("-fixture-" if fixture else "-") + enrollment_nonce
    baseline = lease_identity(read_lease(), scope)
    binding = None
    acknowledgements = []

    def check():
        verify_service()
        need(verify_bridge(bridge_pid) is True and time_ns() // 1_000_000 < expires_ms
             and lease_identity(read_lease(), scope) == baseline, "DECAM_BROKER_CONTINUITY")
        return True

    for action in ACTIONS:
        check()
        with pipe["serve"](endpoint, service_sid=service_sid, operator_sid=operator_sid, fixture=fixture) as handle:
            ready(action)

            def peer(seen):
                return seen == bridge_pid and check()

            def respond(raw, seen):
                nonlocal binding
                need(peer(seen), "DECAM_BROKER_CLIENT")
                request = decode_request(raw, action, scope, binding)
                packet = issue(request)
                need(type(packet) is bytes and 0 < len(packet) <= 4096, "DECAM_BROKER_PERMIT")
                check()
                if action == ACTIONS[0]:
                    binding = request["bindingSha256"]
                return packet

            remaining = (expires_ms - time_ns() // 1_000_000) / 1000
            need(remaining > 0, "DECAM_BROKER_EXPIRED")
            pipe["transact_server"](handle, expected_client=peer, respond=respond, seconds=8,
                                    accept_seconds=min(remaining, 86400))
            check()
            acknowledgements.append(action)
            confirmed(action)
    return acknowledgements


def serve_operator_broker(*, image_path_sha256, bridge, operator_sid, scope,
                          enrollment_nonce, expires_ms, read_lease, issue, ready, confirmed):
    token = load(TOKEN, "d41210d6230f988ed18a0cab5fa44ae8afffe9de220ea35a6d00d64a05afb7a2")
    ids = load(IDENTITY, "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca")
    facts = bridge["facts"]
    need(facts["session"] == scope["session"] and facts["session"] > 0
         and matches(HASH, bridge["imageSha256"]), "DECAM_BROKER_BRIDGE_SCOPE")
    with ExitStack() as stack:
        service_check = stack.enter_context(token["retain_operator"](image_path_sha256))
        held = stack.enter_context(ids["LiveProcess"](facts["pid"]))
        need(held.observe() == facts and ids["image_digest"](Path(facts["exe"])) == bridge["imageSha256"],
             "DECAM_BROKER_BRIDGE_IMAGE")

        def verify_bridge(pid):
            return pid == facts["pid"] and held.observe() == facts

        return serve_bound(enrollment_nonce=enrollment_nonce, expires_ms=expires_ms,
                           service_sid=token["OPERATOR_SID"], operator_sid=operator_sid,
                           bridge_pid=facts["pid"], scope=scope, verify_bridge=verify_bridge,
                           verify_service=service_check, read_lease=read_lease, issue=issue, ready=ready,
                           confirmed=confirmed)
