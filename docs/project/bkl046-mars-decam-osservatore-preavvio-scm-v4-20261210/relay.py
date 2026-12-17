"""Use the local Win32 observer pipe and acknowledge only verified observations."""

from base64 import b64decode, b64encode
import builtins
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
from time import time_ns
from types import ModuleType


ROOT = Path(__file__).resolve().parent
TRANSPORT = ROOT.parent / "BKL046-MARS-DECam-Canale-Osservatore-V3-20261210"
NODE = Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
VERIFIER = ROOT.parent / "BKL046-MARS-DECam-Canale-Osservatore-Operativo-V4-20261210/verifica-pacchetto.cjs"
PINS = {
    TRANSPORT / "canale.py": "a50b7e8a88d670b1b2dde25587dd0aab81c667292d83167d5a759ae1e74f5b51",
    TRANSPORT / "broker_pipe.py": "803dcd327dbd1f4835484e1107d55ab5ef7b2ef1dc554e624b41009af27c2b9c",
    NODE: "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484",
    VERIFIER: "6f7aa88fad378b69bef61d78d57cb278a69596770ef7f712d98f9bafb1e972d9",
}
LEASE_SCOPE = ("operation", "reservation", "originalParentPid", "originalParentFiletime", "session",
               "currentSha256", "activeSha256", "originalSha256")
TICKET_SCOPE = ("pid", "hwnd", "creationFiletime", "imageSha256", "bindingSha256",
                "terminalSha256", "frameSha256", "request", "nonce")
WINDOW_SCOPE = ("operation", "reservation", "originalParentPid", "session")
ACK = b"DECAM_OBSERVER_ACK_VERIFIED"
HEX = re.compile("[0-9a-f]{64}")
NONCE = re.compile("[0-9a-f]{32}")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def pinned(file):
    raw = file.read_bytes()
    need(digest(raw) == PINS[file], "DECAM_OBSERVER_RELAY_DEPENDENCY")
    return raw


def transport():
    pipe_file = TRANSPORT / "broker_pipe.py"
    pipe = ModuleType("pinned_broker_pipe")
    exec(compile(pinned(pipe_file), str(pipe_file), "exec"), pipe.__dict__)

    def scoped_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "broker_pipe" and level == 0:
            return pipe
        return builtins.__import__(name, globals, locals, fromlist, level)

    source = TRANSPORT / "canale.py"
    module = {"__file__": str(source), "__builtins__": {**vars(builtins), "__import__": scoped_import}}
    exec(compile(pinned(source), str(source), "exec"), module)
    return module


def encode(row):
    return json.dumps(row, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def matched(left, right, fields):
    return all(key in left and key in right and type(left[key]) is type(right[key]) and left[key] == right[key]
               for key in fields)


def key_from_chain(chain):
    trust, subject = (b64decode(chain[name], validate=True) for name in ("trustRaw", "subjectRaw"))
    need(digest(trust) == chain["trustSha256"] and digest(subject) == chain["subjectSha256"],
         "DECAM_OBSERVER_RELAY_CHAIN")
    key = json.loads(trust)["observer"]
    expected = json.loads(subject)["observerKeySha256"]
    raw = b64decode(key, validate=True)
    need(len(raw) == 44 and b64encode(raw).decode("ascii") == key and digest(raw) == expected,
         "DECAM_OBSERVER_RELAY_KEY")
    return key, expected


def current_service(link):
    with link["LiveProcess"](os.getpid()) as current:
        facts = current.observe()
        return {"facts": facts, "imageSha256": link["image_digest"](Path(facts["exe"]))}


def verification_budget(expires_ms, now_ms, tolerance_ms):
    remaining_ms = expires_ms - now_ms
    need(0 < remaining_ms <= 5000 + tolerance_ms, "DECAM_OBSERVER_RELAY_DEADLINE")
    return min(remaining_ms, 5000) / 1000


def bind_relay(*, observer, enrollment_nonce, enrollment_expires, chain,
               read_lease, read_window, service=None, fixture=False):
    link = transport()
    need(fixture or service is None, "DECAM_OBSERVER_RELAY_EXTERNAL_SERVICE")
    if service is None:
        service = current_service(link)
    pinned(NODE)
    pinned(VERIFIER)
    key, expected_key = key_from_chain(chain)
    need(type(enrollment_nonce) is str and NONCE.fullmatch(enrollment_nonce)
         and type(enrollment_expires) is int and enrollment_expires > time_ns() // 1_000_000,
         "DECAM_OBSERVER_RELAY_ENROLLMENT")
    address = link["address"] + ("-fixture-" if fixture else "-") + enrollment_nonce
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith("NODE_")}
    attempts, ticket, failed = 0, None, False
    challenges = set()

    def window():
        nonlocal ticket, failed
        need(not failed, "DECAM_OBSERVER_RELAY_FENCED")
        try:
            observed = read_window()
            need(matched(observed, read_lease(), WINDOW_SCOPE)
                 and (ticket is None or matched(ticket, observed, WINDOW_SCOPE + TICKET_SCOPE)),
                 "DECAM_OBSERVER_RELAY_WINDOW")
            ticket = dict(observed)
            return dict(ticket)
        except Exception:
            failed = True
            raise

    def exchange(challenge):
        nonlocal attempts, failed
        need(not failed, "DECAM_OBSERVER_RELAY_FENCED")
        try:
            need(ticket is not None and attempts < link["MAX_EXCHANGES"], "DECAM_OBSERVER_RELAY_ORDER")
            attempts += 1
            lease = read_lease()
            scope = {**{field: lease[field] for field in LEASE_SCOPE},
                     **{field: ticket[field] for field in TICKET_SCOPE}, "subjectSha256": chain["subjectSha256"]}
            need(matched(ticket, lease, WINDOW_SCOPE), "DECAM_OBSERVER_RELAY_WINDOW")
            link["decode_challenge"](encode(challenge), scope)
            nonce = challenge["challenge"]
            need(nonce not in challenges and challenge["expiresMs"] <= enrollment_expires,
                 "DECAM_OBSERVER_RELAY_REPLAY_OR_EXPIRY")
            challenges.add(nonce)
            verified_packet = None

            def verify(packet):
                nonlocal verified_packet
                remaining = verification_budget(challenge["expiresMs"], time_ns() // 1_000_000,
                                                link["CLOCK_READ_TOLERANCE_MS"])
                need(verified_packet is None, "DECAM_OBSERVER_RELAY_DEADLINE")
                answer = subprocess.run([NODE, VERIFIER], input=encode({
                    "challenge": challenge, "packet": b64encode(packet).decode("ascii"),
                    "observerDer": key, "observerKeySha256": expected_key,
                }), capture_output=True, timeout=remaining, env=environment, creationflags=subprocess.CREATE_NO_WINDOW)
                if (answer.returncode != 0 or answer.stdout.strip() != ACK
                        or not matched(lease, read_lease(), LEASE_SCOPE)):
                    return False
                verified_packet = bytes(packet)
                return True

            link["request_observation"](address, enrollment_nonce=enrollment_nonce, scope=scope,
                                        observer=observer, service=service, challenge=challenge,
                                        verify=verify, fixture=fixture)
            need(verified_packet is not None, "DECAM_OBSERVER_RELAY_UNACKNOWLEDGED")
            return b64encode(verified_packet).decode("ascii")
        except Exception:
            failed = True
            raise

    return window, exchange
