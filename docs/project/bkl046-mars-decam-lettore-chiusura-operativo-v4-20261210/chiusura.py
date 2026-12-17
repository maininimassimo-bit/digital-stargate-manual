"""Read a DECam close proposal only after the broker's START confirmation."""

from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parent
WORK = Path("O:/BKL046-MARS-DECam-operazioni-v4")
NODE = Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
NODE_SHA = "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
PROPOSAL = ROOT / "proposta.cjs"
PROPOSAL_SHA = "cbe9c7869ba872fd28eaa95210b4b8a5dd127df37c3fbbdf07f9d59cd98557ac"
PIXINSIGHT = Path("C:/Program Files/PixInsight/bin/PixInsight.exe")
IDENTITY = Path("O:/BKL046-MARS-roundtrip-padre-figlio-v1/identita.py")
IDENTITY_SHA = "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca"
COORDINATOR = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py")
COORDINATOR_SHA = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
HASH = re.compile("[0-9a-f]{64}")
LEASE_FIELDS = ("operation", "reservation", "session", "originalParentPid", "originalParentFiletime",
                "currentSha256", "r4ManifestSha256", "activeSha256", "originalSha256")
SCOPED = ("operation", "reservation", "session", "originalParentPid", "request", "nonce", "descriptorSha256")
FLAGS = {"originalHandleVerified", "startPermitConsumed"}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def match(left, right, fields):
    return all(key in left and key in right and type(left[key]) is type(right[key]) and left[key] == right[key]
               for key in fields)


def read_code(file, expected):
    raw = file.read_bytes()
    need(sha256(raw).hexdigest() == expected, "DECAM_CLOSE_OPERATIVE_CODE")
    return raw


def process_reader(stack, image, expected_hash):
    module = {"__name__": "pinned_decam_identity", "__file__": str(IDENTITY)}
    exec(compile(read_code(IDENTITY, IDENTITY_SHA), str(IDENTITY), "exec"), module)
    coordinator = {"__name__": "pinned_decam_toolhelp", "__file__": str(COORDINATOR)}
    exec(compile(read_code(COORDINATOR, COORDINATOR_SHA), str(COORDINATOR), "exec"), coordinator)
    held, image_pin = None, None

    def observe(ticket, lease):
        nonlocal held, image_pin
        if held is None:
            handle = stack.enter_context(module["LiveProcess"](ticket["pid"]))
            information = image.stat()
            need(module["image_digest"](image) == expected_hash, "DECAM_CLOSE_OPERATIVE_IMAGE")
            held, image_pin = handle, (information.st_ino, information.st_size, information.st_mtime_ns)
        current = held.observe()
        information = image.stat()
        need(match(ticket, current, ("pid", "creationFiletime", "session"))
             and Path(current["exe"]) == image
             and image_pin == (information.st_ino, information.st_size, information.st_mtime_ns)
             and int(current["creationFiletime"]) > int(lease["originalParentFiletime"])
             and coordinator["toolhelp"]()[current["pid"]][1] == lease["originalParentPid"]
             and held.observe() == current, "DECAM_CLOSE_OPERATIVE_PROCESS")

    return observe


class CloseReader:
    def __init__(self, *, scope, read_lease, image_sha256, root, observe_process):
        self.scope, self.read_lease = dict(scope), read_lease
        self.root, self.image_sha = Path(root), image_sha256
        self.observe_process = observe_process
        self.start, self.acknowledged, self.candidate, self.failed = None, False, None, False
        need(self.root.is_absolute() and self.root.drive.upper() == "O:"
             and self.root.resolve(strict=True) == self.root and type(image_sha256) is str
             and HASH.fullmatch(image_sha256), "DECAM_CLOSE_OPERATIVE_SCOPE")
        with NODE.open("rb") as binary:
            need(file_digest(binary, "sha256").hexdigest() == NODE_SHA, "DECAM_CLOSE_NODE_PIN")
        read_code(PROPOSAL, PROPOSAL_SHA)
        self.environment = {key: value for key, value in os.environ.items() if not key.upper().startswith("NODE_")}

    def observe_issued(self, request, packet):
        if request["action"] != "START_NATIVE":
            return
        need(self.start is None and type(packet) is bytes and 0 < len(packet) <= 4096,
             "DECAM_CLOSE_OPERATIVE_START_ORDER")
        body = json.loads(packet)["body"]
        keys = ("operation", "reservation", "session", "slot", "action", "bindingSha256", "entrySha256")
        need(match(body, request, keys) and match(self.scope, request, keys[:4]) and
             all(type(body[key]) is str and HASH.fullmatch(body[key]) for key in keys[-2:]),
             "DECAM_CLOSE_OPERATIVE_START_PACKET")
        self.start = {**{key: body[key] for key in ("reservation", "session", "bindingSha256")},
                      "originalParentPid": self.scope["originalParentPid"]}

    def confirm(self, action):
        if action == "START_NATIVE":
            need(self.start is not None and not self.acknowledged, "DECAM_CLOSE_OPERATIVE_START_ACK")
            self.acknowledged = True

    def read(self):
        need(not self.failed, "DECAM_CLOSE_OPERATIVE_FENCED")
        try:
            need(self.acknowledged, "DECAM_CLOSE_OPERATIVE_START_UNCONFIRMED")
            before = self.read_lease()
            need(match(before, self.scope, SCOPED[:4]), "DECAM_CLOSE_OPERATIVE_LEASE")
            payload = {"root": str(self.root), "scope": self.scope, "start": self.start,
                       "captureImageSha256": self.image_sha}
            result = subprocess.run([NODE, PROPOSAL], input=json.dumps(payload, ensure_ascii=True).encode("ascii"),
                                    timeout=4, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW,
                                    env=self.environment)
            if result.returncode:
                reason = result.stderr.decode("ascii", "replace").strip()
                raise ValueError(reason if re.fullmatch("DECAM_[A-Z0-9_]{1,70}", reason)
                                 else "DECAM_CLOSE_OPERATIVE_PROPOSAL")
            candidate = json.loads(result.stdout)
            need(match(candidate, self.scope, SCOPED) and not FLAGS.intersection(candidate)
                 and candidate["bindingSha256"] == self.start["bindingSha256"],
                 "DECAM_CLOSE_OPERATIVE_TICKET")
            self.observe_process(candidate, before)
            need(match(before, self.read_lease(), LEASE_FIELDS)
                 and (self.candidate is None or self.candidate == candidate), "DECAM_CLOSE_OPERATIVE_DRIFT")
            self.candidate = candidate
            return dict(candidate)
        except Exception:
            self.failed = True
            raise


def installed(stack: ExitStack, *, scope, read_lease, image_sha256):
    return CloseReader(scope=scope, read_lease=read_lease, image_sha256=image_sha256, root=WORK,
                       observe_process=process_reader(stack, PIXINSIGHT, image_sha256))
