"""Bound the illumination of verified F06 flats across attested clock error."""
from bisect import bisect_right
from datetime import datetime, timezone
from decimal import Decimal, localcontext
from fractions import Fraction
from hashlib import sha256
import json
import re

SCHEMA = "BKL051_F06_LIGHT_MONITOR_ENVELOPES_V2"
BINDINGS = ("monitorCalibrationSha256", "monitorClockAttestationSha256",
            "monitorEnvelopeAttestationSha256")
UTC = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?Z")
HEADER_UTC = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})")
DECIMAL = re.compile(r"[0-9]{1,16}(?:\.[0-9]{1,12})?")
DIGEST = re.compile(r"[0-9a-f]{64}")
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
MILLION = 1_000_000


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def number(value):
    require(type(value) is str and DECIMAL.fullmatch(value), "F06_ENVELOPE_DECIMAL")
    return Fraction(value)


def at(value):
    require(type(value) is str and UTC.fullmatch(value), "F06_ENVELOPE_UTC")
    d = datetime.fromisoformat(value[:-1] + "+00:00") - EPOCH
    return (d.days * 86400 + d.seconds) * MILLION + d.microseconds


def microseconds(value, max_seconds, allow_zero=False):
    interval = number(value) * MILLION
    require((0 if allow_zero else 1) <= interval <= max_seconds * MILLION
            and interval.denominator == 1, "F06_ENVELOPE_DURATION")
    return int(interval)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "F06_ENVELOPE_JSON_DUPLICATE")
        result[key] = value
    return result


class Envelope:
    def __init__(self, rows):
        self.rows = rows
        self.starts = [row[0] for row in rows]
        self.ends = [row[1] for row in rows]
        self.prefix = [(Fraction(0), Fraction(0))]
        for start, end, lower, upper in rows:
            a, b = self.prefix[-1]
            self.prefix.append((a + (end-start)*lower, b + (end-start)*upper))

    def integral(self, t, bound):
        i = bisect_right(self.starts, t) - 1
        require(i >= 0 and t <= self.ends[i], "F06_ENVELOPE_COVERAGE")
        return self.prefix[i][bound] + (t-self.starts[i])*self.rows[i][2+bound]

    def means(self, start, duration, error):
        left, right = start - error, start + error
        final = right + duration
        first = bisect_right(self.ends, left)
        last = bisect_right(self.starts, final - 1)
        used = self.rows[first:last]
        require(bool(used) and used[0][0] <= left and used[-1][1] >= final and
                all(a[1] == b[0] for a, b in zip(used, used[1:])), "F06_ENVELOPE_COVERAGE")
        # A sliding integral is piecewise affine. Its extrema are at the
        # clock-error limits or when either exposure edge meets a log edge.
        boundaries = (point for row in used for point in row[:2])
        candidates = {left, right}
        for boundary in boundaries:
            for t in (boundary, boundary - duration):
                if left < t < right:
                    candidates.add(t)
        lower = min(self.integral(t+duration, 0) - self.integral(t, 0) for t in candidates) / duration
        upper = max(self.integral(t+duration, 1) - self.integral(t, 1) for t in candidates) / duration
        amplitude = max(r[3] for r in used) - min(r[2] for r in used)
        return lower, upper, amplitude / lower


def load(raw, log_digest, plan):
    require(type(log_digest) is str and DIGEST.fullmatch(log_digest) and
            sha256(raw).hexdigest() == log_digest, "F06_ENVELOPE_LOG_DIGEST")
    doc = json.loads(raw, object_pairs_hook=unique)
    require(doc["schema"] == SCHEMA, "F06_ENVELOPE_SCHEMA")
    for key in BINDINGS:
        require(type(plan[key]) is str and DIGEST.fullmatch(plan[key]) and doc[key] == plan[key],
                "F06_ENVELOPE_ATTESTATION")
    clock_error = microseconds(plan["maxClockOffsetSeconds"], 60, allow_zero=True)
    require(doc["maxClockOffsetSeconds"] == plan["maxClockOffsetSeconds"], "F06_ENVELOPE_CLOCK_BOUND")
    max_length = microseconds(plan["maxMonitorIntervalSeconds"], 3600)
    rows = []
    for sample in doc["intervals"]:
        first, final = at(sample["startUtc"]), at(sample["endUtc"])
        lo, hi = number(sample["lowerSignal"]), number(sample["upperSignal"])
        require(0 < final-first <= max_length and 0 < lo <= hi, "F06_ENVELOPE_INTERVAL")
        require(not rows or rows[-1][1] <= first, "F06_ENVELOPE_ORDER")
        rows.append((first, final, lo, hi))
    require(bool(rows), "F06_ENVELOPE_EMPTY")
    return Envelope(rows), clock_error


def show(value):
    with localcontext() as context:
        context.prec = 30
        return str(Decimal(value.numerator) / Decimal(value.denominator))


def evaluate(raw, session, plan, checked_headers):
    model, error = load(raw, session["illuminationLogSha256"], plan)
    limits = [number(plan[key]) / MILLION for key in (
        "maxWithinExposureDriftPpm", "maxWithinPairDifferencePpm", "maxBetweenExposureSpanPpm")]
    seen, bounds, details = set(), [], []
    for level in session["levels"]:
        for pair in level["flatPairs"]:
            require(len(pair) == 2, "F06_ENVELOPE_PAIR")
            individual = []
            for item in pair:
                pin = item["headerSha256"]
                h = checked_headers.get(pin)
                require(h is not None and pin not in seen and h["type"] == "FLAT" and
                        number(h["seconds"]) == number(level["seconds"]), "F06_ENVELOPE_HEADER")
                seen.add(pin)
                low, high, drift = model.means(at(h["startUtc"]), microseconds(h["seconds"], 86400), error)
                require(drift <= limits[0], "F06_ENVELOPE_WITHIN")
                individual.append((low, high))
                bounds.append((low, high))
                details.append(dict(headerSha256=pin, lowerMean=show(low), upperMean=show(high),
                                    conservativeWithinExposurePpm=show(drift*MILLION)))
            (a, b), (c, d) = individual
            pair_ppm = max(2*abs(b-c)/(b+c), 2*abs(d-a)/(d+a))
            require(pair_ppm <= limits[1], "F06_ENVELOPE_PAIR_DIFFERENCE")
    require(bool(bounds), "F06_ENVELOPE_NO_FLATS")
    lows, highs = zip(*bounds)
    span = (max(highs) - min(lows)) / (sum(lows)/len(lows))
    require(span <= limits[2], "F06_ENVELOPE_SESSION_SPAN")
    return dict(flatsChecked=len(seen), conservativeSessionSpanPpm=show(span*MILLION),
                exposures=details, attestationsAuthenticated=False, nativeAdmissionRequested=False)


def preflight(root, sessions, plan, reader, validate_headers, logs):
    checked = {}

    def record(identity):
        h = reader(identity)
        fields = h["keywords"]
        if fields.get("IMAGETYP") == ["FLAT"]:
            raw_stamp = fields["DATE-OBS"][0]
            require(HEADER_UTC.fullmatch(raw_stamp), "F06_ENVELOPE_UTC")
            stamp = datetime.fromisoformat(raw_stamp.replace("Z", "+00:00"))
            require(stamp.utcoffset() is not None, "F06_ENVELOPE_UTC")
            pin = h["headerSha256"]
            require(pin not in checked, "F06_ENVELOPE_REUSED_HEADER")
            checked[pin] = dict(startUtc=stamp.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
                                type="FLAT", seconds=fields["EXPTIME"][0])
        return h

    report = validate_headers(root=root, sessions=sessions, plan=plan, reader=record)
    results, global_pins = [], set()
    for session in sessions:
        digest = session["illuminationLogSha256"]
        require(digest in logs, "F06_ENVELOPE_LOG_MISSING")
        result = evaluate(logs[digest], session, plan, checked)
        pins = {row["headerSha256"] for row in result["exposures"]}
        require(not global_pins.intersection(pins), "F06_ENVELOPE_REUSED_HEADER")
        global_pins.update(pins)
        results.append(result)
    require(global_pins == checked.keys(), "F06_ENVELOPE_HEADER_COVERAGE")
    return dict(headerPreflight=report, monitorResults=results, scientificQualified=False,
                nativeAdmissionRequested=False)
