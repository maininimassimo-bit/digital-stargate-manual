"""Validate exact commissioning evidence binding and stale result rejection."""
from copy import deepcopy
from hashlib import sha256
import json
import os

from lega import ACTIVE, HOST, PROBE, SERVICE, filetime, validate


def encode(value):
    return json.dumps(value, sort_keys=True).encode()


def run():
    stamp = "2026-12-02T10:00:00.1234567Z"
    floor = filetime(stamp)
    assert floor % 10000000 == 1234567
    intent = dict(schema="BKL046_PJSR_PROBE_START_INTENT_V1", host=HOST, service=SERVICE,
                  activeSha256=ACTIVE, commissioningManifestSha256=PROBE, startedNotBeforeUtc=stamp)
    report = dict(schema="BKL046_MARS_PJSR_SERVICE_COMMISSIONING_V1", allR4WritesDenied=True,
                  canonicallyAdmitted=False, pixInsightStarted=False, r4ReadOnly={"activeSha256": ACTIVE})
    report_raw = encode(report)
    readback = dict(mode="After", filesVerified=800, resultSha256=sha256(report_raw).hexdigest(),
                    canonicalUnchanged=True, serviceStopped=True, started=False)
    observed = dict(service=SERVICE, state="Stopped", exitCode=0, serviceExit=0,
                    process=dict(pid=1234, session=0, bootId=12, sequence="87",
                                 createdFiletime=str(floor+1)))
    arguments = dict(intent_raw=encode(intent), report_raw=report_raw, readback=readback, observed=observed,
                     boot_id=12, observed_stop=floor+5, report_times=(floor+2, floor+4))
    receipt, pin = validate(**arguments)
    assert sha256(receipt).hexdigest() == pin
    assert validate(**arguments) == (receipt, pin)
    cases = {
        "different_boot": ("PJSR_PROBE_PROCESS", {"boot_id": 13}),
        "unseen_process": ("PJSR_PROBE_PROCESS", {"observed": dict(observed, process={})}),
        "nonzero_exit": ("PJSR_PROBE_SCM_STOP", {"observed": dict(observed, exitCode=1)}),
        "stale_report": ("PJSR_PROBE_TIMELINE", {"report_times": (floor, floor+4)}),
        "late_write": ("PJSR_PROBE_TIMELINE", {"report_times": (floor+2, floor+6)}),
        "unverified_report": ("PJSR_PROBE_INDEPENDENT_READBACK",
                              {"readback": dict(readback, mode="Before")}),
        "tampered_report": ("PJSR_PROBE_INDEPENDENT_READBACK", {"report_raw": report_raw+b" "}),
        "other_reservation": ("PJSR_PROBE_INTENT", {"intent_raw": encode(dict(intent, activeSha256="0"*64))}),
        "duplicate_key": ("PJSR_PROBE_DUPLICATE", {"intent_raw": encode(intent)[:-1]+b',"host":"DSG-SHARED"}'}),
    }
    stale = deepcopy(observed)
    stale["process"]["createdFiletime"] = str(floor-1)
    cases["process_before_intent"] = ("PJSR_PROBE_TIMELINE", {"observed": stale})
    for name, (error, change) in cases.items():
        try:
            validate(**(arguments | change))
        except ValueError as failure:
            assert str(failure) == error, (name, failure)
        else:
            raise RuntimeError(name)
    print(json.dumps(dict(host=os.environ["COMPUTERNAME"], simulated=True, accepted=1,
                          rejected=sorted(cases), fixtureReceiptSha256=pin, serviceUsed=False,
                          r4Admission=False), sort_keys=True, indent=2))


if __name__ == "__main__":
    run()

