"""Bind the service-side permit broker to R4's original process handles."""

from contextlib import contextmanager, ExitStack
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parent
READER = ROOT.parent / "BKL046-MARS-DECam-Prenotazione-Viva-SCM-20261210/osserva.py"
READER_SHA = "dbcfdffeb68c8c7dbeb09afa3008ba1723f129f41228a0154c99f1efa88cddb7"
CHANNEL = ROOT.parent / "BKL046-MARS-DECam-Canale-Firmatario-V4-20261210/collega.py"
CHANNEL_SHA = "c0aa081bc127afc25ccdce047d1eb644f4f0b73cb813467bbc19b930d63b5b76"
FIELDS = ("operation", "reservation", "session", "request", "originalParentPid")
PROJECTION = {"operation", "reservation", "session", "originalParentPid", "currentSha256",
              "r4ManifestSha256", "activeSha256", "originalSha256"}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def load(source, expected):
    raw = source.read_bytes()
    need(sha256(raw).hexdigest() == expected, "DECAM_BROKER_READER_PIN")
    module = {"__name__": "pinned_r4_dependency", "__file__": str(source)}
    exec(compile(raw, str(source), "exec"), module)
    return module


def compare(actual, expected, fields):
    return all(key in actual and key in expected and type(actual[key]) is type(expected[key])
               and actual[key] == expected[key] for key in fields)


@contextmanager
def bind_lease(observer, *, scope, fd3, caller_pid, caller_filetime):
    scope = dict(scope)
    need(type(fd3) is dict and set(fd3) == {"scope", "ack", "grant", "guardian_pid"}
         and all(type(fd3[key]) is dict for key in ("scope", "ack", "grant")),
         "DECAM_BROKER_FD3_SHAPE")
    parent_scope, ack, grant = (dict(fd3[key]) for key in ("scope", "ack", "grant"))
    need(compare(parent_scope, scope, FIELDS) and
         compare(grant, scope, ("currentSha256", "r4ManifestSha256")) and
         compare(ack, {"callerPid": caller_pid}, ("callerPid",)),
         "DECAM_BROKER_FD3_SCOPE")

    with observer(scope=parent_scope, ack=ack, grant=grant, guardian_pid=fd3["guardian_pid"],
                  parent_pid=scope["originalParentPid"], caller_pid=caller_pid,
                  caller_filetime=caller_filetime) as observe:
        closed = False

        def read_lease():
            nonlocal closed
            need(not closed, "DECAM_BROKER_FD3_FENCED")
            try:
                observation = observe()
                observed = observation["node"]
                parent = observation["renderer"]
                need(set(observed) == PROJECTION and compare(observed, scope, (
                    "operation", "reservation", "session", "originalParentPid", "currentSha256",
                    "r4ManifestSha256",
                )) and compare(observed, grant, ("activeSha256", "originalSha256"))
                     and compare(parent, {"parentPid": scope["originalParentPid"],
                                          "parentFiletime": parent_scope["originalParentFiletime"]},
                                 ("parentPid", "parentFiletime")),
                     "DECAM_BROKER_FD3_OBSERVATION")
                return {**observed, "originalParentFiletime": parent["parentFiletime"]}
            except Exception:
                closed = True
                raise

        read_lease()
        try:
            yield read_lease
        finally:
            closed = True


def canonical_lease(**binding):
    return bind_lease(load(READER, READER_SHA)["observe_existing"], **binding)


def serve_with_canonical_lease(*, configuration, lookups, fd3, caller_pid, caller_filetime,
                               image_path_sha256, bridge, operator_sid, scope, enrollment_nonce,
                               expires_ms, ready, confirmed):
    need("lease" not in lookups, "DECAM_BROKER_CALLER_LEASE_NOT_ALLOWED")
    channel = load(CHANNEL, CHANNEL_SHA)
    with ExitStack() as stack:
        reader = None

        def read_lease():
            nonlocal reader
            if reader is None:
                reader = stack.enter_context(canonical_lease(
                    scope=scope, fd3=fd3, caller_pid=caller_pid, caller_filetime=caller_filetime,
                ))
            return reader()

        return channel["serve_with_protected_worker"](
            configuration=configuration, lookups={**lookups, "lease": read_lease},
            image_path_sha256=image_path_sha256, bridge=bridge, operator_sid=operator_sid, scope=scope,
            enrollment_nonce=enrollment_nonce, expires_ms=expires_ms, ready=ready, confirmed=confirmed,
        )
