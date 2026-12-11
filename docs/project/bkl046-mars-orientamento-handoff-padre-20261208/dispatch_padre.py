"""Transport one invocation bound to the signed subject and live R4 parent."""
from hashlib import sha256
import re

from conferma import PIN, require, wire
from rilascio import read_reply
from verifica import OPERATION

NONCE = re.compile(r"[a-f0-9]{32}")
REQUEST = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}")
SCHEMA = "ZTF_ORIENTATION_PARENT_DISPATCH_V1"
FIELDS = {"subjectSha256", "request", "nonce", "liveToken"}
PARAMETERS = {"profile_slot", "title", "window_class", "max_arcsec", "seconds"}


def _pin(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _attempt(admitted, claim, work):
    return dict(admission=admitted, claim=claim, workRoot=work)


def dispatch_frame(handoff, data):
    require(type(data) is dict and set(data) == FIELDS and
            _pin(PIN, data["subjectSha256"]) and _pin(REQUEST, data["request"]) and
            _pin(NONCE, data["nonce"]) and _pin(PIN, data["liveToken"]),
            "ZTF_ORIENTATION_DISPATCH_DATA")
    claim = dict(action="ACQUIRE", claimSha256=handoff["claimSha256"], sessionNonce=handoff["sessionNonce"])
    attempt = _attempt(handoff["admission"], claim, handoff["workRoot"])
    return dict(schema=SCHEMA, attemptSha256=sha256(wire(attempt)).hexdigest(), **data)


def parent_dispatch_reader(stream, *, configuration, parameters, verify_custody):
    require(type(parameters) is dict and set(parameters) == PARAMETERS and
            _pin(PIN, configuration["subjectSha256"]), "ZTF_ORIENTATION_DISPATCH_SETTINGS")
    consumed = False
    parameters = dict(parameters)
    subject = configuration["subjectSha256"]

    def read(authority, admitted, work, claim):
        nonlocal consumed
        require(not consumed, "ZTF_ORIENTATION_DISPATCH_REPLAY")
        consumed = True
        require(verify_custody() is True and authority.read() == admitted and
                admitted["operation"] == OPERATION and work.name == admitted["reservation"] and
                configuration["subjectSha256"] == subject, "ZTF_ORIENTATION_DISPATCH_LIVE")
        frame = read_reply(stream, 5)
        require(type(frame) is dict and set(frame) == FIELDS | {"schema", "attemptSha256"},
                "ZTF_ORIENTATION_DISPATCH_FRAME")
        reconstructed = dispatch_frame(dict(admission=admitted, workRoot=work.as_posix(),
                                             sessionNonce=claim["sessionNonce"], claimSha256=claim["claimSha256"]),
                                       {name: frame[name] for name in FIELDS})
        require(frame == reconstructed and frame["subjectSha256"] == subject,
                "ZTF_ORIENTATION_DISPATCH_BINDING")
        require(verify_custody() is True and authority.read() == admitted,
                "ZTF_ORIENTATION_DISPATCH_LIVE")
        scope = dict(operation=OPERATION, reservation=admitted["reservation"], session=admitted["session"],
                     request=frame["request"], subjectSha256=subject)
        return dict(scope=scope, nonce=frame["nonce"], live_token=frame["liveToken"],
                    configuration=configuration, **parameters)

    return read
