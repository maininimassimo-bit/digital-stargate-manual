"""Serve one layout launch's bounded mailbox from supervised process authority."""
from copy import deepcopy
from hashlib import sha256
import json
import os
import re


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique(pairs):
    row = {}
    for key, value in pairs:
        require(key not in row, "duplicate supervisor request field")
        row[key] = value
    return row


class SupervisorMailbox:
    def __init__(self, directory, spec, verify, handoff, read_stable):
        require(directory.is_absolute() and directory.resolve(strict=True) == directory,
                "supervisor mailbox path differs")
        self.directory = directory
        self.spec = deepcopy(spec)
        self.verify = verify
        self.handoff = handoff
        self.read_stable = read_stable
        self.sequence = 1
        self.helper_bound = False
        self.failed = False

    def serve_next(self):
        """Process one complete request, preserving any prior response on collision."""
        require(not self.failed and self.sequence <= 32, "supervisor mailbox unavailable")
        index = self.sequence
        request = self.directory / f"supervisor-{index}-request.json"
        response = self.directory / f"supervisor-{index}-response.json"
        if not os.path.lexists(request):
            return False
        try:
            require(not os.path.lexists(response), "supervisor response already exists")
            raw, identity = self.read_stable(request, limit=8192)
            row = json.loads(raw, object_pairs_hook=unique)
            require(type(row) is dict and set(row) == {
                "sequence", "action", "launchNonce", "descriptorSha256", "payload",
            }, "supervisor request fields")
            spec = self.spec
            context = spec["context"]
            require(type(row["sequence"]) is int and row["sequence"] == index
                    and row["launchNonce"] == spec["launchNonce"]
                    and row["descriptorSha256"] == context["descriptorSha256"],
                    "supervisor request belongs to another launch")
            payload = row["payload"]
            require(type(payload) is dict and self.verify() == spec["expectedGeneration"],
                    "original supervisor authority changed")
            action = row["action"]
            if index == 1:
                require(action == "boot" and not payload, "boot must be the first request")
                value = spec
            elif action == "verify-process":
                require(payload == {"context": context}, "original process binding differs")
                value = True
            elif action == "helper-handoff":
                require(not self.helper_bound and set(payload) == {"context", "pid", "helperSha256", "nonce"}
                        and payload["context"] == context and type(payload["pid"]) is int
                        and 0 < payload["pid"] < 2**32 and payload["nonce"] == spec["launchNonce"]
                        and payload["helperSha256"] == spec["helperSha256"], "invalid helper handoff request")
                value = self.handoff(payload["pid"])
                require(value["helperPid"] == payload["pid"] and value["launchNonce"] == spec["launchNonce"]
                        and value["generation"] == spec["expectedGeneration"]
                        and value["reservation"] == context["reservation"]
                        and value["descriptorSha256"] == context["descriptorSha256"]
                        and all(re.fullmatch(r"[a-f0-9]{64}", value[key])
                                for key in ("sha256", "helperReadySha256")), "handoff acknowledgement differs")
                self.helper_bound = True
            else:
                raise ValueError("operation outside supervisor mailbox scope")

            reply = dict(sequence=index, requestSha256=sha256(raw).hexdigest(), ok=True, value=value)
            encoded = json.dumps(reply, separators=(",", ":")).encode()
            require(len(encoded) <= 8192, "supervisor response extent")
            staged = response.with_suffix(".tmp")
            with staged.open("xb") as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            require(self.read_stable(request, limit=8192) == (raw, identity)
                    and self.verify() == spec["expectedGeneration"], "request or authority changed before response")
            # On Windows rename fails if the destination exists.
            os.rename(staged, response)
            self.sequence += 1
            return True
        except Exception:
            self.failed = True
            raise
