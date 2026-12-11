"""Transfer a DECam window challenge without giving USER32 work to the service."""

from hashlib import sha256
import json
from os import getpid
from pathlib import Path
import re
from time import time_ns

from broker_pipe import address, need, serve, transact_client, transact_server


SOURCE = Path("O:/BKL046-MARS-roundtrip-padre-figlio-v1/identita.py")
data = SOURCE.read_bytes()
need(sha256(data).hexdigest() == "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca",
     "DECAM_OBSERVER_IDENTITY_PIN")
identity = {"__file__": str(SOURCE)}
exec(compile(data, str(SOURCE), "exec"), identity)
LiveProcess = identity["LiveProcess"]
image_digest = identity["image_digest"]
OPERATION = "BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001"
PROTOCOL = "BKL046_DECAM_INTERACTIVE_WINDOW_V1"
MAX_EXCHANGES = 3
CLOCK_READ_TOLERANCE_MS = 32


def canonical(row):
    return json.dumps(row, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def check_pair(*, name, enrollment_nonce, scope, observer, service, local_pid, fixture):
    expected_endpoint = address + ("-fixture-" if fixture else "-") + enrollment_nonce
    need(re.fullmatch("[0-9a-f]{32}", enrollment_nonce) and name == expected_endpoint
         and observer["pid"] != service["pid"] and getpid() == local_pid
         and scope["operation"] == OPERATION and scope["session"] == observer["session"]
         and observer["session"] > 0 and (fixture or service["session"] == 0),
         "DECAM_OBSERVER_PIPE_BINDING")


def check_process(handle, expected, *, verify_image=False):
    need(handle.observe() == expected["facts"], "DECAM_OBSERVER_PIPE_PROCESS")
    if verify_image:
        need(image_digest(Path(expected["facts"]["exe"])) == expected["imageSha256"],
             "DECAM_OBSERVER_PIPE_IMAGE")
    return True


def decode_challenge(raw, scope):
    challenge = json.loads(raw)
    now = time_ns() // 1_000_000
    need(type(challenge) is dict and canonical(challenge) == raw
         and set(challenge) == {"schema", "challenge", "scope", "issuedMs", "expiresMs"}
         and challenge["schema"] == PROTOCOL and re.fullmatch("[0-9a-f]{32}", challenge["challenge"])
         and canonical(challenge["scope"]) == canonical(scope)
         and type(challenge["issuedMs"]) is int and type(challenge["expiresMs"]) is int
         and challenge["issuedMs"] <= now + CLOCK_READ_TOLERANCE_MS and now < challenge["expiresMs"]
         and challenge["expiresMs"] - challenge["issuedMs"] == 5000,
         "DECAM_OBSERVER_PIPE_CHALLENGE")
    return challenge


def serve_observer(name, *, enrollment_nonce, scope, observer, service, observer_sid, service_sid,
                   enrollment_expires, respond, ready, read_scope, fixture=False):
    own, caller = observer["facts"], service["facts"]
    check_pair(name=name, enrollment_nonce=enrollment_nonce, scope=scope, observer=own, service=caller,
               local_pid=own["pid"], fixture=fixture)
    # check_pair only needs the original reservation/session binding. A window does not yet exist.
    baseline = {key: scope[key] for key in ("operation", "reservation", "session", "originalParentPid")}
    need(callable(read_scope), "DECAM_OBSERVER_SCOPE_READER")

    def snapshot():
        current = read_scope()
        need(type(current) is dict and all(type(current.get(key)) is type(value)
             and current[key] == value for key, value in baseline.items()), "DECAM_OBSERVER_SCOPE_DRIFT")
        return canonical(current)

    seen = set()
    with LiveProcess(own["pid"]) as own_handle, LiveProcess(caller["pid"]) as caller_handle:
        check_process(own_handle, observer, verify_image=True)
        check_process(caller_handle, service, verify_image=True)
        for index in range(MAX_EXCHANGES):
            with serve(name, observer_sid=observer_sid, service_sid=service_sid, fixture=fixture) as handle:
                ready(index)

                def peer(pid):
                    return pid == caller["pid"] and check_process(caller_handle, service)

                def reply(raw, pid):
                    need(peer(pid) and check_process(own_handle, observer), "DECAM_OBSERVER_PIPE_CALLER")
                    observed = snapshot()
                    request = decode_challenge(raw, json.loads(observed))
                    token = request["challenge"]
                    need(token not in seen and request["expiresMs"] <= enrollment_expires,
                         "DECAM_OBSERVER_PIPE_REPLAY_OR_ENROLLMENT")
                    seen.add(token)
                    packet = respond(request)
                    need(snapshot() == observed, "DECAM_OBSERVER_SCOPE_DRIFT")
                    decode_challenge(raw, json.loads(observed))
                    need(peer(pid) and check_process(own_handle, observer), "DECAM_OBSERVER_PIPE_DRIFT")
                    return packet

                remaining = (enrollment_expires - time_ns() // 1_000_000) / 1000
                transact_server(handle, expected_client=peer, respond=reply, seconds=5, accept_seconds=remaining)


def request_observation(name, *, enrollment_nonce, scope, observer, service, challenge, verify, fixture=False):
    own, peer = service["facts"], observer["facts"]
    check_pair(name=name, enrollment_nonce=enrollment_nonce, scope=scope, observer=peer, service=own,
               local_pid=own["pid"], fixture=fixture)
    with LiveProcess(own["pid"]) as own_handle, LiveProcess(peer["pid"]) as peer_handle:
        check_process(own_handle, service, verify_image=True)
        check_process(peer_handle, observer, verify_image=True)
        raw = canonical(challenge)
        decode_challenge(raw, scope)

        def verify_bound(packet):
            decode_challenge(raw, scope)
            return (check_process(own_handle, service) and check_process(peer_handle, observer)
                    and verify(packet) is True and check_process(peer_handle, observer))

        return transact_client(name, raw, expected_server=peer["pid"], verify_reply=verify_bound,
                               seconds=5, fixture=fixture)
