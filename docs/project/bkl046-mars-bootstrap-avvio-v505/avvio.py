"""One-shot bootstrap launch contract. The caller supplies locked custody and SCM."""
from base64 import b64decode, b64encode
from hashlib import sha256
import json
from pathlib import Path
import re

MARKER = "bootstrap-dispatch.json"
TERMINAL = "bootstrap-observed.json"
BOOT = 24
ATTEMPT = "bdb77fdc16f34fe98136f290772768da"
POLICY = "c5828b4f89f4139a407005380847bccf5a48770e8f3e40938b76403d3ac4ecaa"
CONFIG = "1c0352cd2fe2d500d7c7be06f90852a7bfaa61b4598b92aaf06cddbeb08c62bd"
DEPLOYMENT = "0bcc91d945f92afddb0d489a6545e00ff90ec51e5e94e0aeff5fb2e6cc7a5958"
SERVICE_SID = "S-1-5-80-623455025-3015614041-2324537614-2483259741-915180139"
RESERVATION = "4cbfc473-7bd6-4314-a58c-92728127a9e8"
DIGEST = re.compile(r"[a-f0-9]{64}")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(row, *, sorted_keys=True):
    return (json.dumps(row, sort_keys=sorted_keys, separators=(",", ":"), allow_nan=False) + "\n").encode()


def verify_public_bundle(raw):
    need(0 < len(raw) <= 50000, "BOOTSTRAP_HANDOFF_BUNDLE_SIZE")
    row = json.loads(raw)
    need(isinstance(row, dict) and list(row) == [
        "schema","serviceSid","publicDer","publicSha256","cipher","cipherSha256"]
        and row["schema"] == "BKL046_MARS_PJSR_BOOTSTRAP_KEY_V1"
        and row["serviceSid"] == SERVICE_SID and encode(row, sorted_keys=False) == raw,
        "BOOTSTRAP_HANDOFF_BUNDLE_SCOPE")
    public, wrapped = (b64decode(row[key], validate=True) for key in ("publicDer","cipher"))
    need(b64encode(public).decode() == row["publicDer"] and b64encode(wrapped).decode() == row["cipher"]
         and len(public) == 44 and public.startswith(bytes.fromhex("302a300506032b6570032100"))
         and len(wrapped) > 0 and digest(public) == row["publicSha256"]
         and digest(wrapped) == row["cipherSha256"], "BOOTSTRAP_HANDOFF_BUNDLE_PINS")
    return row["publicSha256"]


def run(root, plan_sha, *, before, guard_marker, guard_start, observe, start_service,
        read_outputs, verify_receipt, prove_r4, publish, read):
    """Call under the transition lock; release the R4 lock during service execution."""
    need(DIGEST.fullmatch(plan_sha), "BOOTSTRAP_HANDOFF_PLAN")
    root = Path(root)
    marker_path, terminal_path = root/MARKER, root/TERMINAL
    initial = before()
    expected = {"bootId":BOOT,"attempt":ATTEMPT,"workerPolicySha256":POLICY}
    need(encode(initial) == encode(expected), "BOOTSTRAP_HANDOFF_INITIAL")
    marker = encode({"schema":"BKL046_MARS_BOOTSTRAP_DISPATCH_ONCE_V1","planSha256":plan_sha,
                     "configurationSha256":CONFIG,"deploymentReadbackSha256":DEPLOYMENT,**expected})
    marker_pin = digest(marker)
    invoked = False

    def dispatch():
        nonlocal invoked
        need(encode(before()) == encode(expected), "BOOTSTRAP_HANDOFF_INITIAL_DRIFT")
        guard_marker()
        need(publish(marker_path, marker) == marker_pin and read(marker_path) == marker,
             "BOOTSTRAP_HANDOFF_MARKER")
        guard_start()
        need(read(marker_path) == marker, "BOOTSTRAP_HANDOFF_MARKER_DRIFT")
        start_service()
        invoked = True

    seen = observe(dispatch)
    need(invoked, "BOOTSTRAP_HANDOFF_NO_START")
    observation = seen["observation"]
    process = observation["process"]
    stop = seen["observedStopFiletime"]
    need(type(process["bootId"]) is int and process["bootId"] == BOOT
         and type(process["session"]) is int and process["session"] == 0
         and type(process["pid"]) is int and process["pid"] > 0
         and all(re.fullmatch(r"[1-9][0-9]*", process[key]) for key in ("createdFiletime","sequence")),
         "BOOTSTRAP_HANDOFF_PROCESS")
    receipt, bundle, receipt_times, bundle_times = read_outputs()
    need(seen["readyFiletime"] <= seen["dispatchFiletime"] <= int(process["createdFiletime"])
         <= bundle_times[0] <= bundle_times[1] <= receipt_times[0] <= receipt_times[1] <= stop,
         "BOOTSTRAP_HANDOFF_TIME")
    public = verify_public_bundle(bundle)
    r4 = prove_r4()
    need(r4["reservation"] == RESERVATION and r4["releaseAbsent"] is True
         and type(r4["writeRightsDenied"]) is int and r4["writeRightsDenied"] == 60, "BOOTSTRAP_HANDOFF_R4")
    result = verify_receipt(receipt, expected, observation, digest(bundle), r4)
    need(result == {"publicSha256":public,"bundleSha256":digest(bundle),"receiptSha256":digest(receipt)}
         and read(marker_path) == marker, "BOOTSTRAP_HANDOFF_RESULT")
    terminal = encode({"schema":"BKL046_MARS_BOOTSTRAP_OBSERVED_V1","planSha256":plan_sha,
                       "dispatchMarkerSha256":marker_pin,"configurationSha256":CONFIG,
                       "process":process,"observedStopFiletime":str(stop),**expected,**result,
                       "r4Retained":r4,"canonicallyAdmitted":False,"pixInsightStarted":False})
    end = digest(terminal)
    need(publish(terminal_path, terminal) == end and read(terminal_path) == terminal,
         "BOOTSTRAP_HANDOFF_TERMINAL")
    return {"terminalSha256":end,"observedPid":process["pid"],**result,
            "canonicallyAdmitted":False,"pixInsightStarted":False}