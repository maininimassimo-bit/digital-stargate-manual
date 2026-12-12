"""One-shot recovery transaction, called inside the protected transition lock."""
from hashlib import sha256
import json
from pathlib import Path
import re
from uuid import UUID

DISPATCH = "probe-dispatch.json"
TERMINAL = "probe-terminal.json"
HEX = re.compile(r"[a-f0-9]{64}")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def encode(row):
    return (json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def run(protected, candidate, *, prerequisites, guard_before_marker, guard_before_start,
        guard_before_terminal, observe, dispatch, bind_result, publish, read):
    """Reuse the legacy marker pathname and wrap the independently bound result."""
    protected = Path(protected)
    attempt = UUID(candidate["attempt"])
    need(attempt.version == 4 and str(attempt) == candidate["attempt"]
         and str(attempt) != candidate["reservation"], "RECOVERY_ATTEMPT")
    need(candidate["schema"] == "BKL046_MARS_RECOVERY_DESIGN_V1"
         and candidate["priorStartExclusionProven"] is False
         and candidate["dispatchAuthorized"] is False and candidate["pixInsightAuthorized"] is False,
         "RECOVERY_DESIGN")
    active = candidate["activeAndAcquiredSha256"]
    original = candidate["originalSha256"]
    historical = candidate["historicalIntentSha256"]
    boot = candidate["observedBootId"]
    need(type(boot) is int and boot > 0 and all(HEX.fullmatch(pin) for pin in (active, original, historical)),
         "RECOVERY_PINS")
    initial = prerequisites()
    intent, earliest, floor = initial
    need(sha256(intent).hexdigest() == historical, "RECOVERY_HISTORICAL_INTENT")
    candidate_pin = sha256(encode(candidate)).hexdigest()
    marker_path = protected / DISPATCH
    marker = encode({
        "schema": "BKL046_MARS_RECOVERY_DISPATCH_ONCE_V1",
        "attempt": str(attempt),
        "designSha256": candidate_pin,
        "bootId": boot,
        "reservation": candidate["reservation"],
        "activeSha256": active,
        "originalSha256": original,
        "historicalIntentSha256": historical,
        "priorStartExclusionProven": False,
    })
    marker_pin = sha256(marker).hexdigest()
    dispatch_completed = False

    def start():
        nonlocal dispatch_completed
        guard_before_marker()
        need(prerequisites() == initial, "RECOVERY_PREREQUISITES_DRIFT")
        need(publish(marker_path, marker) == marker_pin and read(marker_path) == marker, "RECOVERY_MARKER")
        guard_before_start()
        need(read(marker_path) == marker, "RECOVERY_MARKER_DRIFT")
        dispatch()
        dispatch_completed = True

    observed = observe(start)
    need(dispatch_completed, "RECOVERY_START_NOT_OBSERVED")
    observation = observed["observation"]
    process = observation["process"]
    stop = observed["observedStopFiletime"]
    need(floor <= observed["readyFiletime"] <= observed["dispatchFiletime"]
         <= int(process["createdFiletime"]) <= stop
         and process["bootId"] == boot and process["session"] == 0
         and observation["state"] == "Stopped"
         and type(observation["exitCode"]) is int and observation["exitCode"] == 0
         and type(observation["serviceExit"]) is int and observation["serviceExit"] == 0,
         "RECOVERY_OBSERVATION")
    receipt, pin = bind_result(earliest, observation, boot, stop)
    need(sha256(receipt).hexdigest() == pin, "RECOVERY_BINDER_PIN")
    bound = json.loads(receipt)
    need(bound["attemptSha256"] == historical and bound["activeSha256"] == active
         and bound["observedProcess"] == process and bound["observedStopFiletime"] == str(stop)
         and HEX.fullmatch(bound["resultSha256"]), "RECOVERY_BINDER_SCOPE")
    guard_before_terminal()
    need(read(marker_path) == marker, "RECOVERY_MARKER_DRIFT")
    terminal = encode({
        "schema": "BKL046_MARS_RECOVERY_TERMINAL_V1",
        "attempt": str(attempt), "designSha256": candidate_pin, "dispatchMarkerSha256": marker_pin,
        "bootId": boot, "reservation": candidate["reservation"], "activeSha256": active,
        "originalSha256": original, "historicalIntentSha256": historical,
        "observedProcess": process, "observedStopFiletime": str(stop),
        "resultSha256": bound["resultSha256"], "boundReceiptSha256": pin,
        "boundReceiptUtf8": receipt.decode("utf-8"),
        "priorStartExclusionProven": False,
        "serviceCommissioningObserved": True, "pixInsightStarted": False,
        "canonicallyAdmitted": False,
    })
    terminal_path = protected / TERMINAL
    expected = sha256(terminal).hexdigest()
    need(publish(terminal_path, terminal) == expected and read(terminal_path) == terminal, "RECOVERY_TERMINAL")
    return expected