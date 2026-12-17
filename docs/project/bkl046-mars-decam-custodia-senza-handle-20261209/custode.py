"""Retain the original parent and handles after an uncertain native outcome."""

import json
import os
from subprocess import TimeoutExpired
from time import sleep


EXIT_UNCERTAIN = 41


def record(directory, leaf, row):
    """Write diagnostics locally without changing or authorizing R4 state."""
    data = json.dumps(row, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)
    with (directory / leaf).open("x", encoding="ascii") as output:
        output.write(data + "\n")
        output.flush()
        os.fsync(output.fileno())


def execute(attempt, continuation, subject_sha256):
    try:
        return attempt.run(**continuation)
    except BaseException as last_error:
        if not attempt.dispatch_may_have_started:
            raise
        # Keep a reference to the entire attempt. Its locks and windows are still owned here.
        hold(attempt, continuation, subject_sha256, type(last_error).__name__)
        raise SystemExit(EXIT_UNCERTAIN) from None


def hold(attempt, continuation, subject_sha256, error_class):
    scope, grant = continuation["scope"], continuation["grant"]
    row = {
        "schema": "BKL046_DECAM_UNCERTAIN_CUSTODY_V1",
        "operation": scope["operation"],
        "reservation": scope["reservation"],
        "originalParentPid": scope["originalParentPid"],
        "originalParentFiletime": scope["originalParentFiletime"],
        "subjectSha256": subject_sha256,
        "activeSha256": grant["activeSha256"],
        "originalSha256": grant["originalSha256"],
        "errorClass": error_class,
        "releaseAuthorized": False,
    }

    def persist(leaf, observed):
        try:
            output = attempt.diagnostic_directory()
            record(output, leaf, {**row, **observed})
        except (OSError, ValueError):
            # A full or replaced output directory cannot authorize release or break custody.
            pass

    owner = attempt.owner
    pid = owner.child.pid if owner is not None and owner.child is not None else None
    persist("custodia-incerta.json", {"state": "HELD", "observedChildPid": pid})
    while True:
        try:
            if pid is None:
                # Windows dispatch was entered but there is no attested child handle.
                sleep(5)
                continue
            facts = owner.wait_original_exit(5)
            if (facts["state"] != "ORIGINAL_HANDLE_EXIT_OBSERVED"
                    or facts["sameOriginalPopenAndHandle"] is not True or facts["pid"] != pid):
                raise ValueError("DECAM_UNCERTAIN_EXIT_NOT_ATTESTED")
        except TimeoutExpired:
            continue
        except (OSError, ValueError, KeyboardInterrupt):
            sleep(1)
            continue
        persist("custodia-uscita-osservata.json", {"state": "EXIT_OBSERVED_RETAINED", "exit": facts})
        return
