"""Tie the original START packet to the close evidence and signed window channel."""

from base64 import b64decode
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parent
WORKER = ROOT / "worker-operativo.cjs"
WORKER_SHA = "7839a990c000c70aacea858ec0ddcb91b051ae47193d1ad1ab0b965d9b43ab47"
LEASE_SHA = "6149263963a380e97a54efb6ad2b4d5725601b5ac28c3b7b3559e0e22ab5921e"
SCOPE_FIELDS = ("descriptorSha256", "nonce", "operation", "originalParentPid", "request", "reservation", "session")
CONSUME_SHA = "3beb6fccc9180cb291167e8dd03b3e45615695c80eb5123cec535b63fa630c11"
RELAY_SHA = "34f6289d6719303d13eb7941b139b37fe039d4ad26818841719270f3404f3c82"
CLOSE_SHA = "a0378de5b28190a36d8afcd12f379eb5513d4cdf0197e909d2b94ae7a45ed828"


def load(relative, expected):
    source = ROOT.parent / relative
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError("DECAM_START_INGRESS_DEPENDENCY")
    module = {"__name__": "pinned_start_dependency", "__file__": str(source)}
    exec(compile(raw, str(source), "exec"), module)
    return module


def serve(*, configuration, observer, usage, acquisition_sha256, fd3, caller_pid, caller_filetime,
          image_path_sha256, bridge, operator_sid, scope, enrollment_nonce, expires_ms, ready, confirmed):
    if set(usage) != {"enrolled", "enrolled_id", "actions", "actions_id"}:
        raise ValueError("DECAM_CONSUME_INGRESS_DIRECTORIES")
    channel = load("BKL046-MARS-DECam-Canale-Firmatario-V4-20261210/collega.py",
                   "c0aa081bc127afc25ccdce047d1eb644f4f0b73cb813467bbc19b930d63b5b76")
    broker = load("BKL046-MARS-DECam-Broker-Operatore-V4-20261210/broker.py",
                  "0ad045b7ab60fe90f94471880bf69f05c0fc8a6fc03b901bc7e2bc655c0494bd")
    lease = load("BKL046-MARS-DECam-Lettore-Prova-Grafica-V4-20261210/lettore.py", LEASE_SHA)
    consume = load("BKL046-MARS-DECam-Consumo-Operativo-V4-20261210/consumo.py", CONSUME_SHA)
    relay = load("BKL046-MARS-DECam-Canale-Osservatore-Operativo-V4-20261210/relay.py", RELAY_SHA)
    close = load("BKL046-MARS-DECam-Lettore-Chiusura-Operativo-V4-20261210/chiusura.py", CLOSE_SHA)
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
        claim = {"operation": verified_scope["operation"], "sessionNonce": enrollment_nonce,
                 "enrollmentSha256": sha256(b64decode(chain["enrollmentRaw"], validate=True)).hexdigest(),
                 "operatorGrantSha256": sha256(b64decode(chain["ownerRaw"], validate=True)).hexdigest(),
                 "subjectSha256": sha256(b64decode(chain["subjectRaw"], validate=True)).hexdigest()}
        if claim["subjectSha256"] != chain["subjectSha256"]:
            raise ValueError("DECAM_CONSUME_INGRESS_SUBJECT")
        durable = consume["Consume"](**usage, claim=claim, acquisition_sha256=acquisition_sha256,
                                     read_lease=read_lease)
        original_close = close["installed"](stack, scope=verified_scope, read_lease=read_lease,
                                            image_sha256=chain["installedPixInsightSha256"])
        read_candidate, window_exchange = relay["bind_relay"](
            observer=observer, enrollment_nonce=enrollment_nonce, enrollment_expires=expires_ms,
            chain=chain, read_lease=read_lease, read_window=original_close.read,
        )
        chain["preparedScope"] = {key: verified_scope[key] for key in SCOPE_FIELDS}
        worker = stack.enter_context(channel["worker_at"](WORKER, WORKER_SHA, {**configuration, "chain": chain},
                                    {"window": read_candidate, "windowChallenge": window_exchange,
                                     "claim": durable.read_claim, "consume": durable.consume_action,
                                     "startMaterial": reject_start_lookup,
                                     "service": service, "lease": read_lease}))

        def signed(request):
            packet = worker(request)
            original_close.observe_issued(request, packet)
            return packet

        def acknowledged(action):
            original_close.confirm(action)
            confirmed(action)

        return broker["serve_operator_broker"](
            image_path_sha256=image_path_sha256, bridge=bridge, operator_sid=operator_sid, scope=verified_scope,
            enrollment_nonce=enrollment_nonce, expires_ms=expires_ms, read_lease=read_lease,
            issue=signed, ready=ready, confirmed=acknowledged,
        )
