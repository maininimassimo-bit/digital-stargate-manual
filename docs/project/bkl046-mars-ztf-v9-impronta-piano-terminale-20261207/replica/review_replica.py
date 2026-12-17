"""Review adapter for the isolated R4 test harness. No production entry point."""
from hashlib import sha256
import json
from pathlib import Path

EVALUATOR_SHA = "fcad8d7f94b36b99ee754f10cf0f40978da20f14aa21ef1d42c9af9e04cdf3b7"
BINDING = ("operation", "request", "reservation", "session", "invocation", "field", "nonce", "descriptorSha256")


def canonical(raw):
    obj = json.loads(raw)
    if type(obj) is not dict or raw != json.dumps(
        obj, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":")
    ):
        raise ValueError("Noncanonical replica frame")
    return obj


def digest(raw):
    return sha256(raw.encode("ascii")).hexdigest()


def evaluate(transcript, *, reservation, actual_pid, actual_creation, reader_verified,
             exit_code, release_verified, signed_binding_sha256, evaluator):
    if transcript is None:
        return evaluator(None, None)
    if not reader_verified:
        raise ValueError("Replica transcript without reader attestation")
    frames = canonical(transcript)
    if frames.get("signedBindingSha256") != signed_binding_sha256:
        raise ValueError("Replica signed binding differs")
    if (frames["schema"] != "BKL046_ZTF_M20_PARENT_TRANSCRIPT_V3" or frames["pid"] != actual_pid
            or frames["creationFiletime"] != actual_creation):
        raise ValueError("Replica process differs")
    start, claim, receipt, readback = (
        canonical(frames[name]) for name in ("continuation", "claim", "receipt", "readback")
    )
    expected = ("BKL046_ZTF_M20_CONTINUATION_START_V1", "BKL046_ZTF_M20_TERMINAL_CLAIM_V2",
                "BKL046_ZTF_M20_TERMINAL_RECEIPT_V2", "BKL046_ZTF_M20_TERMINAL_RECEIPT_READ_V2")
    if tuple(frame["schema"] for frame in (start, claim, receipt, readback)) != expected:
        raise ValueError("Replica frame schema differs")
    if start["reservation"] != reservation or start["session"] != frames["session"]:
        raise ValueError("Replica reservation or session differs")
    scope = {key: start[key] for key in BINDING}
    scope["continuationStartSha256"] = digest(frames["continuation"])
    for frame in (claim, receipt, readback):
        if any(type(frame[key]) is not type(value) or frame[key] != value for key, value in scope.items()):
            raise ValueError("Replica frame scope differs")
    if receipt["claimSha256"] != digest(frames["claim"]) or readback["receiptSha256"] != digest(frames["receipt"]):
        raise ValueError("Replica terminal digest differs")
    scope["claimSha256"] = receipt["claimSha256"]
    return evaluator(receipt, dict(**scope, originalProcessVerified=True, terminalRereadVerified=True,
                                   ordinaryExitVerified=exit_code == 0, releaseVerified=release_verified))


def run_case(transcript, *, reservation, actual_pid, actual_creation, reader_verified, exit_code, release_verified, signed_binding_sha256):
    path = Path("O:/BKL046-MARS-ZTF-Criteri-Esito-Candidato-20261207/valuta.py")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != EVALUATOR_SHA:
        raise ValueError("Offline evaluator pin differs")
    module = {"__name__": "pinned_evaluator", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), module)
    inputs = dict(reservation=reservation, actual_pid=actual_pid, actual_creation=actual_creation,
                  reader_verified=reader_verified, exit_code=exit_code, release_verified=release_verified,
                  signed_binding_sha256=signed_binding_sha256,evaluator=module["m20"])
    result = evaluate(transcript, **inputs)
    negatives = {}
    if transcript is not None and release_verified:
        outer = json.loads(transcript)
        swap_receipt = json.loads(outer["receipt"])
        swap_receipt["outcome"] = "UNEXPECTED_MODEL_OUTCOME"
        outer["receipt"] = json.dumps(swap_receipt, sort_keys=True, separators=(",", ":"))
        swapped = json.dumps(outer, sort_keys=True, separators=(",", ":"))
        for case, value, options, expected in (
            ("modifiedReceipt", swapped, inputs, "Replica terminal digest differs"),
            ("foreignPlan", transcript, dict(inputs,signed_binding_sha256="0"*64), "Replica signed binding differs"),
            ("foreignReservation", transcript, dict(inputs, reservation="foreign"), "Replica reservation or session differs"),
            ("foreignCreationTime", transcript, dict(inputs, actual_creation="1"), "Replica process differs"),
        ):
            try:
                evaluate(value, **options)
            except ValueError as exc:
                if str(exc) != expected:
                    raise
                negatives[case] = True
            else:
                raise ValueError(f"Bad replica control accepted: {case}")
    return dict(result=result, negatives=negatives)
