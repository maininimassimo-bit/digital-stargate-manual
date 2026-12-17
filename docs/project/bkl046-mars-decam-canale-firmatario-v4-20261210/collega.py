"""Own a private, bounded pipe to the DECam signing worker."""

from base64 import b64decode
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
from queue import Empty, Full, Queue
import subprocess
from threading import Event, Thread
from time import monotonic


ROOT = Path(__file__).resolve().parent
NODE = Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
NODE_SHA = "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
SOURCE = ROOT / "worker.cjs"
SOURCE_SHA = "cd4ba860b87440217d0fd441c5eb7013145b72eebf95091b64dd3cd1b0f67423"
ACTIONS = ("START_NATIVE", "CLOSE_NATURAL")
LOOKUPS = {"service", "claim", "lease", "startMaterial", "window", "windowChallenge", "consume"}
WITH_DATA = {"windowChallenge", "consume"}
LIMIT = 65536


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique(pairs):
    found = {}
    for key, value in pairs:
        need(key not in found, "DECAM_SIGNER_DUPLICATE_FIELD")
        found[key] = value
    return found


def pinned(file, expected):
    raw = file.read_bytes()
    need(sha256(raw).hexdigest() == expected, "DECAM_SIGNER_EXECUTABLE_PIN")
    return raw


class PrivateSigner:
    def __init__(self, process, lookups):
        need(set(lookups) == LOOKUPS and all(callable(read) for read in lookups.values()),
             "DECAM_SIGNER_OBSERVATIONS")
        self.process, self.lookups = process, dict(lookups)
        self.incoming = Queue(maxsize=2)
        self.closed = Event()
        self.phase, self.failed = 0, False
        self.reader = Thread(target=self._collect, daemon=True)
        self.reader.start()

    def _collect(self):
        while not self.closed.is_set():
            data = self.process.stdout.readline(LIMIT + 1)
            while not self.closed.is_set():
                try:
                    self.incoming.put(data, timeout=0.05)
                    break
                except Full:
                    continue
            if not data or len(data) > LIMIT:
                return

    def _send(self, value):
        raw = json.dumps(value, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii") + b"\n"
        need(len(raw) <= LIMIT, "DECAM_SIGNER_FRAME_BOUND")
        self.process.stdin.write(raw)
        self.process.stdin.flush()

    def _receive(self, deadline):
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise TimeoutError("DECAM_SIGNER_DEADLINE")
        try:
            raw = self.incoming.get(timeout=remaining)
        except Empty as error:
            raise TimeoutError("DECAM_SIGNER_DEADLINE") from error
        need(raw.endswith(b"\n") and len(raw) <= LIMIT, "DECAM_SIGNER_FRAME_OR_EOF")
        row = json.loads(raw, object_pairs_hook=unique)
        need(type(row) is dict, "DECAM_SIGNER_FRAME")
        return row

    def _result(self, phase, message, deadline):
        self._send(message)
        consumed = False
        for expected in range(1, 49):
            row = self._receive(deadline)
            if row.get("kind") != "lookup":
                return row
            need(set(row) == {"kind", "phase", "step", "verb", "data"}
                 and type(row["phase"]) is int and row["phase"] == phase
                 and type(row["step"]) is int and row["step"] == expected
                 and row["verb"] in self.lookups, "DECAM_SIGNER_CORRELATION")
            verb, data = row["verb"], row["data"]
            need(type(data) is dict if verb in WITH_DATA else data is None, "DECAM_SIGNER_LOOKUP_SCOPE")
            need(phase != 0 or verb == "service", "DECAM_SIGNER_CONFIG_LOOKUP")
            need(phase != 1 or verb not in {"window", "windowChallenge"}, "DECAM_SIGNER_START_LOOKUP")
            if verb == "consume":
                need(not consumed, "DECAM_SIGNER_CONSUME_REPEATED")
                consumed = True
            value = self.lookups[verb](data) if verb in WITH_DATA else self.lookups[verb]()
            need(monotonic() < deadline, "DECAM_SIGNER_LOOKUP_DEADLINE")
            self._send({"kind": "value", "phase": phase, "step": expected, "value": value})
        raise ValueError("DECAM_SIGNER_LOOKUP_COUNT")

    def configure(self, configuration):
        need(set(configuration) == {"chain", "root", "trustObservation"}, "DECAM_SIGNER_CONFIGURATION")
        ready = self._result(0, {"kind": "configure", **configuration}, monotonic() + 8)
        need(ready == {"kind": "ready"}, "DECAM_SIGNER_READY")

    def issue(self, request):
        need(not self.failed, "DECAM_SIGNER_FENCED")
        try:
            phase = self.phase + 1
            need(phase <= len(ACTIONS) and request["action"] == ACTIONS[phase - 1], "DECAM_SIGNER_PHASE")
            row = self._result(phase, {"kind": "issue", "phase": phase, "request": request}, monotonic() + 8)
            need(set(row) == {"kind", "phase", "packet", "sha256"} and row["kind"] == "permit"
                 and type(row["phase"]) is int and row["phase"] == phase, "DECAM_SIGNER_PERMIT_SCOPE")
            packet = b64decode(row["packet"], validate=True)
            need(0 < len(packet) <= 4096 and sha256(packet).hexdigest() == row["sha256"],
                 "DECAM_SIGNER_PERMIT_PIN")
            body = json.loads(packet, object_pairs_hook=unique)["body"]
            need(all(body.get(key) == value and type(body[key]) is type(value)
                     for key, value in request.items()), "DECAM_SIGNER_PERMIT_REQUEST")
            self.phase = phase
            return packet
        except Exception:
            self.failed = True
            raise


@contextmanager
def worker_at(source, pin, configuration, lookups):
    pinned(NODE, NODE_SHA)
    pinned(source, pin)
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("NODE_")}
    child = subprocess.Popen([NODE, source], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env,
                             stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    worker = None
    try:
        worker = PrivateSigner(child, lookups)
        worker.configure(configuration)
        yield worker.issue
        need(worker.phase == len(ACTIONS) and not worker.failed, "DECAM_SIGNER_INCOMPLETE")
        need(child.wait(timeout=3) == 0, "DECAM_SIGNER_EXIT")
    finally:
        if worker is not None:
            worker.closed.set()
        if child.poll() is None:
            child.kill()
            child.wait(timeout=5)
        if worker is not None:
            worker.reader.join(timeout=1)
        child.stdin.close()
        child.stdout.close()


def open_signer(configuration, lookups):
    return worker_at(SOURCE, SOURCE_SHA, configuration, lookups)


def serve_with_protected_worker(*, configuration, lookups, image_path_sha256, bridge,
                                operator_sid, scope, enrollment_nonce, expires_ms, ready, confirmed):
    broker_source = ROOT.parent / "BKL046-MARS-DECam-Broker-Operatore-V4-20261210/broker.py"
    broker_raw = pinned(broker_source, "0ad045b7ab60fe90f94471880bf69f05c0fc8a6fc03b901bc7e2bc655c0494bd")
    broker = {"__name__": "pinned_broker", "__file__": str(broker_source)}
    exec(compile(broker_raw, str(broker_source), "exec"), broker)
    token = broker["load"](broker["TOKEN"], "d41210d6230f988ed18a0cab5fa44ae8afffe9de220ea35a6d00d64a05afb7a2")
    need(set(lookups) == LOOKUPS - {"service"}, "DECAM_SIGNER_PROTECTED_LOOKUPS")
    with token["retain_operator"](image_path_sha256) as verify_service:
        def service():
            verify_service()
            return True

        with open_signer(configuration, {**lookups, "service": service}) as issue:
            return broker["serve_operator_broker"](
                image_path_sha256=image_path_sha256, bridge=bridge, operator_sid=operator_sid,
                scope=scope, enrollment_nonce=enrollment_nonce, expires_ms=expires_ms,
                read_lease=lookups["lease"], issue=issue, ready=ready, confirmed=confirmed,
            )
