"""Bind a close decision to the DECam stage replies already authenticated on the original pipe."""
from hashlib import sha256
import json
from os import fsync
from pathlib import Path

from trasporto import encode, metadata


FIELDS = ("Orion", "M20")


def require(ok, code):
    if not ok:
        raise ValueError(code)


def digest(raw):
    return sha256(raw).hexdigest()


class TerminalEvidence:
    def __init__(self, directory, scope, invocations, nonce, descriptor, *, assert_live, assert_stage):
        self._directory = Path(directory)
        self._scope = dict(scope)
        self._invocations = dict(invocations)
        self._nonce = nonce
        self._descriptor = descriptor
        self._assert_live = assert_live
        self._assert_stage = assert_stage
        self._stages = {}
        self._terminal = None

    def observe_authenticated(self, slot, raw):
        index = len(self._stages) + 1
        require(index <= len(FIELDS) and self._terminal is None, "DECAM_TERMINAL_STAGE_COUNT")
        field = FIELDS[index-1]
        require(dict(slot) == dict(self._scope, field=field, invocation=self._invocations[field]),
                "DECAM_TERMINAL_STAGE_SCOPE")
        request = self._directory / f"stage-{index}-request.json"
        reply = self._directory / f"stage-{index}-reply.json"
        sent = metadata(request)
        received = metadata(reply)
        body = json.loads(raw)
        require(received[0] == raw and body["requestSha256"] == digest(sent[0]),
                "DECAM_TERMINAL_AUTHENTICATED_BYTES")
        self._stages[field] = (request, reply, sent, received, body["evidence"]["record"]["scope"])

    def seal(self, outcome, sequence):
        require(self._terminal is None and type(outcome) is str and outcome and
                type(sequence) is int and sequence in (1, 2) and len(self._stages) == sequence,
                "DECAM_TERMINAL_INCOMPLETE")
        self._check_stages()
        rows = [dict(field=field, requestSha256=digest(entry[2][0]), replySha256=digest(entry[3][0]))
                for field, entry in self._stages.items()]
        report = dict(schema="BKL046_DECAM_TERMINAL_V1", scope=self._scope, nonce=self._nonce,
                      slot=221, descriptorSha256=self._descriptor, outcome=outcome, stages=rows)
        raw = encode(report)
        path = self._directory / "decam-terminal.json"
        with path.open("xb") as file:
            file.write(raw)
            file.flush()
            fsync(file.fileno())
        self._terminal = metadata(path)
        require(self._terminal[0] == raw, "DECAM_TERMINAL_RECEIPT_DRIFT")

    def _check_stages(self):
        require(self._assert_live(self._scope) is True, "DECAM_TERMINAL_ADMISSION")
        for request, reply, sent, received, scope in self._stages.values():
            require(metadata(request) == sent and metadata(reply) == received,
                    "DECAM_TERMINAL_STAGE_DRIFT")
            require(self._assert_stage(scope) is True, "DECAM_TERMINAL_STAGE_CUSTODY")
            require(metadata(request) == sent and metadata(reply) == received,
                    "DECAM_TERMINAL_STAGE_DRIFT")
        require(self._assert_live(self._scope) is True, "DECAM_TERMINAL_ADMISSION")

    def for_close(self):
        require(self._terminal is not None, "DECAM_TERMINAL_UNSEALED")
        self._check_stages()
        path = self._directory / "decam-terminal.json"
        require(metadata(path) == self._terminal, "DECAM_TERMINAL_RECEIPT_DRIFT")
        raw = self._terminal[0]
        return dict(observed=json.loads(raw), receiptSha256=digest(raw))
