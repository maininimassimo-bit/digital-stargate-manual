from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

from illuminazione import SCHEMA, evaluate

mon, clock, a, b = [x * 64 for x in "abcd"]
plan = dict(monitorCalibrationSha256=mon, monitorClockAttestationSha256=clock,
            maxMonitorIntervalSeconds="1", maxWithinExposureDriftPpm="100",
            maxWithinPairDifferencePpm="100", maxBetweenExposureSpanPpm="100")
headers = {a: dict(startUtc="2026-12-04T00:00:00.500000Z", seconds="1.50", type="FLAT"),
           b: dict(startUtc="2026-12-04T00:00:02Z", seconds="1.50", type="FLAT")}
base = dict(schema=SCHEMA, monitorCalibrationSha256=mon, monitorClockAttestationSha256=clock,
            intervals=[dict(startUtc=f"2026-12-04T00:00:0{i}Z",
                            endUtc=f"2026-12-04T00:00:0{i+1}Z", meanSignal=value)
                       for i, value in enumerate(("1000", "1000.010", "1000.030", "1000.040"))])

def verify(data, *, header_set=headers, digest=None, limits=plan):
    raw = json.dumps(data).encode()
    session = dict(illuminationLogSha256=digest or sha256(raw).hexdigest(),
                   levels=[dict(seconds="1.5", flatPairs=[[dict(headerSha256=a), dict(headerSha256=b)]])])
    return evaluate(raw, session, limits, header_set)

def changed(index, **fields):
    document = deepcopy(base)
    document["intervals"][index].update(fields)
    return document

def rejected(name, expected, data, **args):
    try:
        verify(data, **args)
    except ValueError as error:
        if str(error) == expected:
            return dict(case=name, refusal=expected)
        raise
    raise AssertionError(f"Accepted invalid case {name}")

accepted = verify(base)
assert accepted["flatsChecked"] == 2
assert accepted["exposures"][0]["monitorMean"].startswith("1000.00666")
assert accepted["sessionMonitorSpanPpm"] == "26.666"
cases = [
    rejected("altered_bytes", "F06_LIGHT_LOG_DIGEST", base, digest="f"*64),
    rejected("wrong_monitor", "F06_LIGHT_MONITOR_BINDING", dict(base, monitorCalibrationSha256="f"*64)),
    rejected("overlap", "F06_LIGHT_INTERVAL_ORDER", changed(1, startUtc="2026-12-04T00:00:00.900000Z",
                                                            endUtc="2026-12-04T00:00:01.900000Z")),
    rejected("coverage_gap", "F06_LIGHT_COVERAGE_GAP", changed(1, startUtc="2026-12-04T00:00:01.001000Z")),
    rejected("oversized_interval", "F06_LIGHT_INTERVAL_DURATION", changed(1, endUtc="2026-12-04T00:00:02.001000Z")),
    rejected("spike", "F06_LIGHT_WITHIN_EXPOSURE_DRIFT", changed(1, meanSignal="1005")),
    rejected("pair_instability", "F06_LIGHT_PAIR_DIFFERENCE", changed(3, meanSignal="1000.060"),
             limits=dict(plan, maxWithinPairDifferencePpm="20")),
    rejected("session_instability", "F06_LIGHT_SESSION_SPAN", base,
             limits=dict(plan, maxBetweenExposureSpanPpm="25")),
    rejected("wrong_frame_duration", "F06_LIGHT_FLAT_BINDING", base,
             header_set=dict(headers, **{a: dict(headers[a], seconds="1.51")})),
]
with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    json.dump(dict(valid=accepted, refusals=cases, laboratoryFixtureOnly=True, physicalQualification=False),
              out, sort_keys=True, indent=2)
    out.write("\n")
