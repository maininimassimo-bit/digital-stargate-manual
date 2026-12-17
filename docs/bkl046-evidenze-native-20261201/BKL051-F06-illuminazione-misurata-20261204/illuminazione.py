"""Link external light-monitor samples to the actual F06 flat exposure windows."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from hashlib import sha256
import json
import re

DIGEST = re.compile(r"[0-9a-f]{64}")
SCHEMA = "BKL051_F06_LIGHT_MONITOR_INTERVALS_V1"


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def number(value):
    check(type(value) is str and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value), "F06_LIGHT_DECIMAL")
    result = Decimal(value)
    check(result > 0, "F06_LIGHT_NONPOSITIVE")
    return result


def utc(value):
    check(type(value) is str and value.endswith("Z"), "F06_LIGHT_UTC")
    return datetime.fromisoformat(value[:-1] + "+00:00").astimezone(timezone.utc)


def micros(start, stop):
    delta = stop - start
    return (delta.days * 86400 + delta.seconds) * 1000000 + delta.microseconds


def end_time(start, seconds):
    duration = number(seconds) * 1000000
    check(duration == duration.to_integral_value(), "F06_LIGHT_EXPOSURE_PRECISION")
    check(duration <= Decimal(86400) * 1000000, "F06_LIGHT_EXPOSURE_RANGE")
    return start + timedelta(microseconds=int(duration))


def fingerprint(raw, expected):
    check(type(expected) is str and DIGEST.fullmatch(expected) and
          sha256(raw).hexdigest() == expected, "F06_LIGHT_LOG_DIGEST")


def parse(raw, digest, plan):
    fingerprint(raw, digest)
    document = json.loads(raw)
    check(document["schema"] == SCHEMA, "F06_LIGHT_SCHEMA")
    for field in ("monitorCalibrationSha256", "monitorClockAttestationSha256"):
        expected = plan[field]
        check(type(expected) is str and DIGEST.fullmatch(expected) and document[field] == expected,
              "F06_LIGHT_MONITOR_BINDING")
    rows = []
    limit = number(plan["maxMonitorIntervalSeconds"]) * 1000000
    for sample in document["intervals"]:
        first, last = utc(sample["startUtc"]), utc(sample["endUtc"])
        check(0 < micros(first, last) <= limit, "F06_LIGHT_INTERVAL_DURATION")
        check(not rows or rows[-1][1] <= first, "F06_LIGHT_INTERVAL_ORDER")
        rows.append((first, last, number(sample["meanSignal"])))
    check(bool(rows), "F06_LIGHT_EMPTY")
    return rows


def exposure(rows, start, stop):
    count = 0
    integrated = Decimal(0)
    values = []
    for first, last, signal in rows:
        overlap = micros(max(first, start), min(last, stop))
        if overlap > 0:
            count += overlap
            integrated += overlap * signal
            values.append(signal)
    check(count == micros(start, stop), "F06_LIGHT_COVERAGE_GAP")
    mean = integrated / count
    return mean, (max(values) - min(values)) / mean


def ppm(fraction):
    return str((fraction * 1000000).quantize(Decimal("0.001")))


def evaluate(raw, session, plan, checked_headers):
    """Use only the timestamps, durations and flat identity returned by header preflight."""
    rows = parse(raw, session["illuminationLogSha256"], plan)
    max_drift = number(plan["maxWithinExposureDriftPpm"]) / 1000000
    max_difference = number(plan["maxWithinPairDifferencePpm"]) / 1000000
    max_session_span = number(plan["maxBetweenExposureSpanPpm"]) / 1000000
    details, means, seen = [], [], set()
    for level in session["levels"]:
        for pair in level["flatPairs"]:
            statistics = []
            for item in pair:
                pin = item["headerSha256"]
                header = checked_headers[pin]
                check(pin not in seen and header["type"] == "FLAT" and
                      number(header["seconds"]) == number(level["seconds"]), "F06_LIGHT_FLAT_BINDING")
                seen.add(pin)
                start = utc(header["startUtc"])
                mean, drift = exposure(rows, start, end_time(start, header["seconds"]))
                check(drift <= max_drift, "F06_LIGHT_WITHIN_EXPOSURE_DRIFT")
                statistics.append(mean)
                means.append(mean)
                details.append({"headerSha256": pin, "monitorMean": str(mean),
                                "sampleRangePpmOfMean": ppm(drift)})
            check(len(statistics) == 2, "F06_LIGHT_PAIR_SIZE")
            a, b = statistics
            check(2 * abs(a - b) <= max_difference * (a + b), "F06_LIGHT_PAIR_DIFFERENCE")
    check(bool(means), "F06_LIGHT_NO_FLATS")
    span = (max(means) - min(means)) / (sum(means) / len(means))
    check(span <= max_session_span, "F06_LIGHT_SESSION_SPAN")
    return {"flatsChecked": len(seen), "sessionMonitorSpanPpm": ppm(span), "exposures": details,
            "monitorProvenanceEstablishedByThisCheck": False, "nativeAdmissionRequested": False}


def preflight(root, sessions, plan, reader, validate_headers, logs):
    """Run header intake first and derive monitor windows from the same header bytes."""
    checked = {}

    def record(identity):
        header = reader(identity)
        fields = header["keywords"]
        if fields.get("IMAGETYP") == ["FLAT"]:
            start = datetime.fromisoformat(fields["DATE-OBS"][0].replace("Z", "+00:00"))
            check(start.utcoffset() is not None, "F06_LIGHT_UTC")
            canonical = start.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
            checked[header["headerSha256"]] = dict(startUtc=canonical, type="FLAT",
                                                  seconds=fields["EXPTIME"][0])
        return header

    identity_report = validate_headers(root=root, sessions=sessions, plan=plan, reader=record)
    results = []
    for session in sessions:
        digest = session["illuminationLogSha256"]
        check(digest in logs, "F06_LIGHT_LOG_MISSING")
        results.append(evaluate(logs[digest], session, plan, checked))
    check(sum(item["flatsChecked"] for item in results) == len(checked), "F06_LIGHT_FLAT_COVERAGE")
    return dict(headerPreflight=identity_report, monitorResults=results,
                nativeAdmissionRequested=False, scientificQualified=False)
