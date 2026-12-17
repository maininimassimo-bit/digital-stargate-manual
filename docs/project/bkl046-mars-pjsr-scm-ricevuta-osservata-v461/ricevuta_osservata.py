"""Bind, persist and reread terminal commissioning evidence after observation."""
from hashlib import sha256
import json
import os
from pathlib import Path


EVIDENCE = "probe-terminal.json"
DISPATCH = "probe-dispatch.json"
TARGET_RESULT = "probe-output/probe-result.json"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def absent(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return
    raise FileExistsError(path)


def prerequisites(control, evidence_root, binder):
    intent_raw, _ = binder["bounded_file"](control / "start-intent.json", 2048)
    attempt = binder["decode"](intent_raw)
    need(set(attempt) == {"schema", "host", "service", "startedNotBeforeUtc", "activeSha256",
                          "commissioningManifestSha256"} and
         attempt["schema"] == "BKL046_PJSR_PROBE_START_INTENT_V1" and attempt["host"] == binder["HOST"]
         and attempt["service"] == binder["SERVICE"] and attempt["activeSha256"] == binder["ACTIVE"]
         and attempt["commissioningManifestSha256"] == binder["PROBE"], "PJSR_ONE_RUN_INTENT")
    floor = binder["filetime"](attempt["startedNotBeforeUtc"])
    absent(evidence_root / DISPATCH)
    absent(evidence_root / EVIDENCE)
    absent(control / TARGET_RESULT)
    return intent_raw, attempt["startedNotBeforeUtc"], floor


def publish_exclusive(destination, data, create, readback):
    with create(destination) as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    reread = readback(destination)
    need(reread == data, "PJSR_ONE_RUN_RECEIPT_DRIFT")
    return sha256(reread).hexdigest()


def run(control, protected, *, binder, runner, watch, dispatch, after, create_file, read_file, boot_id):
    """Call only while the stable administrative root and its lock are held."""
    control, protected = Path(control), Path(protected)
    before, earliest, floor = prerequisites(control, protected, binder)

    def start():
        current, current_earliest, current_floor = prerequisites(control, protected, binder)
        need((current, current_earliest, current_floor) == (before, earliest, floor), "PJSR_ONE_RUN_INTENT_DRIFT")
        marker = {"schema": "BKL046_MARS_PROBE_DISPATCH_ONCE_V1", "bootId": boot_id,
                  "attemptSha256": sha256(before).hexdigest(), "activeSha256": binder["ACTIVE"]}
        encoded = (json.dumps(marker, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()
        publish_exclusive(protected / DISPATCH, encoded, create_file, read_file)
        dispatch()

    observed = runner(watch, start)
    need(floor <= observed["readyFiletime"] <= observed["dispatchFiletime"]
         <= int(observed["observation"]["process"]["createdFiletime"])
         <= observed["observedStopFiletime"], "PJSR_ONE_RUN_OBSERVATION_ORDER")
    verified = after(earliest)
    raw, _ = binder["bounded_file"](control / "start-intent.json", 2048)
    need(raw == before, "PJSR_ONE_RUN_INTENT_DRIFT")
    receipt, pin = binder["read_and_bind"](control, verified, observed["observation"], boot_id=boot_id,
                                           observed_stop=observed["observedStopFiletime"])
    current, _ = binder["bounded_file"](control / "start-intent.json", 2048)
    need(current == before and binder["decode"](receipt)["attemptSha256"] == sha256(before).hexdigest(),
         "PJSR_ONE_RUN_INTENT_DRIFT")
    destination = protected / EVIDENCE
    need(publish_exclusive(destination, receipt, create_file, read_file) == pin, "PJSR_ONE_RUN_RECEIPT_PIN")
    return {"schema": "BKL046_MARS_PROBE_OBSERVED_HANDOFF_V1", "probeTerminalSha256": pin,
            "activeSha256": binder["ACTIVE"], "receipt": str(destination),
            "terminalObserved": True, "canonicallyAdmitted": False, "pixInsightStarted": False}

