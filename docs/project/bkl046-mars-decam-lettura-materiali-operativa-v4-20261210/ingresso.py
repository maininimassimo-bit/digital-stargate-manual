"""Use the canonical R4 reader and the signer that rereads START material itself."""

from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parent
WORKER = ROOT / "worker-operativo.cjs"
WORKER_SHA = "e38291b206125b441741656c4d04a4a8f8833a4bc38a3ebe9d487f9d2b3407dd"
LEASE_SHA = "6149263963a380e97a54efb6ad2b4d5725601b5ac28c3b7b3559e0e22ab5921e"
SCOPE_FIELDS = ("descriptorSha256", "nonce", "operation", "originalParentPid", "request", "reservation", "session")


def load(relative, expected):
    source = ROOT.parent / relative
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError("DECAM_START_INGRESS_DEPENDENCY")
    module = {"__name__": "pinned_start_dependency", "__file__": str(source)}
    exec(compile(raw, str(source), "exec"), module)
    return module


def serve(*, configuration, lookups, fd3, caller_pid, caller_filetime, image_path_sha256, bridge,
          operator_sid, scope, enrollment_nonce, expires_ms, ready, confirmed):
    if set(lookups) != {"claim", "window", "windowChallenge", "consume"}:
        raise ValueError("DECAM_START_INGRESS_LOOKUPS")
    channel = load("BKL046-MARS-DECam-Canale-Firmatario-V4-20261210/collega.py",
                   "c0aa081bc127afc25ccdce047d1eb644f4f0b73cb813467bbc19b930d63b5b76")
    broker = load("BKL046-MARS-DECam-Broker-Operatore-V4-20261210/broker.py",
                  "0ad045b7ab60fe90f94471880bf69f05c0fc8a6fc03b901bc7e2bc655c0494bd")
    lease = load("BKL046-MARS-DECam-Lettore-Prova-Grafica-V4-20261210/lettore.py", LEASE_SHA)
    token = broker["load"](broker["TOKEN"], "d41210d6230f988ed18a0cab5fa44ae8afffe9de220ea35a6d00d64a05afb7a2")

    def reject_start_lookup():
        raise ValueError("DECAM_START_INGRESS_EXTERNAL_MATERIAL")

    with ExitStack() as stack:
        verify_service = stack.enter_context(token["retain_operator"](image_path_sha256))

        def service():
            verify_service()
            return True

        verified_scope = broker["checked_scope"](scope)
        read_lease = stack.enter_context(lease["canonical_lease"](
            scope=verified_scope, fd3=fd3, caller_pid=caller_pid, caller_filetime=caller_filetime,
        ))
        chain = dict(configuration["chain"])
        if "preparedScope" in chain:
            raise ValueError("DECAM_START_INGRESS_EXTERNAL_SCOPE")
        chain["preparedScope"] = {key: verified_scope[key] for key in SCOPE_FIELDS}
        worker = stack.enter_context(channel["worker_at"](WORKER, WORKER_SHA, {**configuration, "chain": chain},
                                    {**lookups, "startMaterial": reject_start_lookup,
                                     "service": service, "lease": read_lease}))
        return broker["serve_operator_broker"](
            image_path_sha256=image_path_sha256, bridge=bridge, operator_sid=operator_sid, scope=verified_scope,
            enrollment_nonce=enrollment_nonce, expires_ms=expires_ms, read_lease=read_lease,
            issue=worker, ready=ready, confirmed=confirmed,
        )
