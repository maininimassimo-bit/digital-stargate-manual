"""Verify lifecycle invariants in two DECam replica cycle reports."""

import argparse
from hashlib import sha256
import json
from pathlib import Path


def verify(path):
    raw = path.read_bytes()
    report = json.loads(raw)
    if not (report["realPermitNamedPipe"] is True and report["installedFd3AdapterWrapper"] is True
            and report["actualDpapiCurrentUser"] is True and report["actualProofsWithEphemeralKeys"] is True
            and report["actualParentStageReceipts"] is True and report["producerScientificPixelsSimulated"] is True
            and report["canonicalAdmissionRequested"] is False and report["pixInsightStarted"] is False):
        raise ValueError("Replica scope differs")
    valid, refused = report["cases"]
    if not (valid["mode"] == "valid" and valid["pipeAcknowledgements"] == ["START_NATIVE", "CLOSE_NATURAL"]
            and valid["signCount"] == 2 and valid["challengeCount"] == 3 and valid["exitObserved"]
            and valid["releaseCalls"] == 1 and valid["released"] is True and valid["releaseAfterParentExit"] is True
            and valid["closePosted"] is True and valid["exitCode"] == 0 and valid["actualStageReceipts"] == 3):
        raise ValueError("Replica release evidence differs")
    if not (refused["mode"] == "replayedObservation" and refused["pipeAcknowledgements"] == ["START_NATIVE"]
            and refused["signCount"] == 1 and refused["challengeCount"] == 2 and not refused["exitObserved"]
            and refused["releaseCalls"] == 0 and refused["released"] is False and refused["closePosted"] is False):
        raise ValueError("Replica refusal evidence differs")
    terminal = json.dumps(valid["terminalReceipt"], sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    if sha256(terminal).hexdigest() != valid["terminalSha256"]:
        raise ValueError("Terminal receipt differs")
    return {"reportSha256": sha256(raw).hexdigest(), "reservation": valid["terminalReceipt"]["reservation"],
            "releaseCalls": valid["releaseCalls"], "negativeReleaseCalls": refused["releaseCalls"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", nargs=2, type=Path)
    args = parser.parse_args()
    rows = [verify(path) for path in args.reports]
    if rows[0]["reservation"] == rows[1]["reservation"]:
        raise ValueError("The two executions share a reservation")
    print(json.dumps({"schema": "BKL046_DECAM_V4_PIPE_CYCLE_VERIFICATION_V1",
                      "replicas": rows, "qualifiedForProduction": False, "nativeAdmissionRequested": False},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
