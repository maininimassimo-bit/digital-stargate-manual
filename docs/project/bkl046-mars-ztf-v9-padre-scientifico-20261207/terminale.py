"""M20 terminal evidence over the already admitted and attributed local pipe."""
from hashlib import sha256
import json
import re

CLAIM = "BKL046_ZTF_M20_TERMINAL_CLAIM_V2"
RECEIPT = "BKL046_ZTF_M20_TERMINAL_RECEIPT_V2"
KINDS = ("before", "after", "console")
FLAGS = ("attempted", "modelValid", "unexpectedModelFile", "treatmentPublished")
OUTCOMES = frozenset({
    "NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW", "INCONCLUSIVE_MISSING_ATTEMPT",
    "UNEXPECTED_REFERENCE_CHANGE", "UNEXPECTED_TREATMENT_PUBLICATION", "UNEXPECTED_MODEL_OUTCOME",
    "INCONCLUSIVE_MISSING_MODEL_OR_PUBLICATION_STATE", "INCONCLUSIVE_MISSING_DIAGNOSTIC",
    "INCONCLUSIVE_FAILURE_REASON",
})
LIMITS = {"before": 80*1024**2, "after": 80*1024**2, "console": 8*1024**2}


def wire(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode("ascii")


def digest(raw):
    return sha256(raw).hexdigest()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


class TerminalExchange:
    def __init__(self, publication, *, expected, start_frame, live, acquire,
                 review_console, verify_diagnostic, verify_terminal, baseline_pin, signed_binding_sha256):
        self.publication = publication
        self.expected = dict(expected)
        self.live = live
        self.acquire = acquire
        self.review_console = review_console
        self.verify_diagnostic = verify_diagnostic
        self.verify_terminal = verify_terminal
        need(isinstance(signed_binding_sha256,str) and re.fullmatch(r"[a-f0-9]{64}",signed_binding_sha256),
             "M20_TERMINAL_SIGNED_PLAN_PIN")
        self.signed_binding_sha256=signed_binding_sha256
        self.used = False
        self.transcript = None
        self.start_frame = start_frame
        self.baseline_pin = dict(baseline_pin)
        binding = publication.binding
        canonical_start = json.loads(start_frame)
        need(start_frame == wire(canonical_start) and
             canonical_start["schema"] == "BKL046_ZTF_M20_CONTINUATION_START_V1" and
             canonical_start["field"] == "M20" and expected["field"] == "M20" and
             all(canonical_start[key] == expected[key] for key in ("operation", "request", "reservation", "session", "invocation")) and
             all(canonical_start[key] == binding[key] for key in ("nonce", "descriptorSha256")) and
             digest(start_frame) == expected["continuationStartSha256"], "M20_TERMINAL_START_BINDING")
        self.scope = {key: canonical_start[key] for key in
                      ("operation", "request", "reservation", "session", "invocation", "field", "nonce", "descriptorSha256")}

    def assert_live(self):
        need(self.publication.accepted and self.live(self.expected.copy()) is True, "M20_TERMINAL_ADMISSION_LOST")
        self.publication._peer()
        self.publication._time()

    def run(self):
        need(not self.used, "M20_TERMINAL_REPLAY")
        self.used = True
        self.assert_live()
        raw = self.publication._read()
        need(len(raw) <= 2048, "M20_TERMINAL_CLAIM_BOUNDS")
        value = json.loads(raw)
        fixed = {**self.scope, "schema": CLAIM, "continuationStartSha256": self.expected["continuationStartSha256"]}
        need(type(value) is dict and raw == wire(value) and
             set(value) == set(fixed) | set(FLAGS) | {"startOrdinal", "endOrdinal", "artifacts"} and
             all(type(value[key]) is type(item) and value[key] == item for key, item in fixed.items()),
             "M20_TERMINAL_CLAIM_SCOPE")
        need(all(type(value[key]) is bool for key in FLAGS) and
             type(value["startOrdinal"]) is int and type(value["endOrdinal"]) is int and
             1 <= value["startOrdinal"] < value["endOrdinal"] <= 2**53-1, "M20_TERMINAL_CLAIM_STATE")
        declarations = value["artifacts"]
        need(type(declarations) is dict and set(declarations) == set(KINDS), "M20_TERMINAL_CLAIM_ARTIFACTS")
        for role in KINDS:
            pin = declarations[role]
            need(type(pin) is dict and set(pin) == {"byteLength", "sha256", "objectId"} and
                 type(pin["byteLength"]) is int and 0 < pin["byteLength"] <= LIMITS[role] and
                 type(pin["sha256"]) is str and re.fullmatch(r"[a-f0-9]{64}", pin["sha256"]) and
                 type(pin["objectId"]) is str and re.fullmatch(r"ntfs:[a-f0-9]{16}:[a-f0-9]{32}", pin["objectId"]),
                 "M20_TERMINAL_CLAIM_PIN")
        need(len({pin["objectId"] for pin in declarations.values()}) == len(KINDS), "M20_TERMINAL_CLAIM_ALIAS")
        need(declarations["before"] == self.baseline_pin, "M20_TERMINAL_BASELINE_PIN")
        held = {}
        for role in KINDS:
            self.assert_live()
            result = self.acquire(self.expected.copy(), role, declarations[role].copy())
            need(type(result) is dict and result.get("pin") == declarations[role], "M20_TERMINAL_HELD_PIN:" + role)
            held[role] = result
        self.assert_live()
        window = {key:value[key] for key in ("startOrdinal", "endOrdinal")}
        review = self.review_console(self.expected.copy(), window.copy(), held["console"]["bytes"])
        outcome = self.verify_terminal(self.expected, {**self.expected, **window,
            **{key:value[key] for key in FLAGS}, "artifacts": declarations,
            "independentDiagnostic": review}, held, self.verify_diagnostic)
        need(outcome in OUTCOMES, "M20_TERMINAL_UNKNOWN_OUTCOME")
        self.assert_live()
        reply = wire({**fixed, "schema": RECEIPT, "claimSha256": digest(raw), "outcome": outcome})
        need(len(reply) <= 2048, "M20_TERMINAL_RECEIPT_BOUNDS")
        self.publication.connection.send_bytes(f"{len(reply):04x}".encode("ascii")+reply)
        readback = wire({**fixed, "schema": "BKL046_ZTF_M20_TERMINAL_RECEIPT_READ_V2",
                         "receiptSha256": digest(reply)})
        need(self.publication._read()==readback, "M20_TERMINAL_RECEIPT_READ_DIFFERS")
        self.assert_live()
        self.transcript = wire(dict(schema="BKL046_ZTF_M20_PARENT_TRANSCRIPT_V3",
            signedBindingSha256=self.signed_binding_sha256,pid=self.expected["pid"],
            creationFiletime=str(self.expected["processCreationFiletime"]),session=self.expected["session"],
            continuation=self.start_frame.decode("ascii"),claim=raw.decode("ascii"),receipt=reply.decode("ascii"),
            readback=readback.decode("ascii")))
        return outcome
