"""Publish summary fields from archived CloudWatcher CSVs for AllSky Manciano."""
import csv
import json
import math
import re
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
CONDITIONS = ("Clear", "Cloudy", "Overcast")


# Match the decimal syntax shared with the invariant-culture publisher.
# Python float() alone accepts underscores and non-ASCII digits.
DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?")


def sample_reader(lines):
    reader = csv.DictReader(lines, strict=True)
    fields = reader.fieldnames or []
    required = {"Date", "Time", "Cloud Condition", "Rain Condition",
                "Ambient Temperature", "Relative Humidity", "Wind Value"}
    if not required.issubset(fields) or len(set(fields)) != len(fields):
        raise ValueError("Invalid CSV header")
    return reader


def sample_time(row):
    text = f'{row["Date"]} {row["Time"]}'
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}", text):
        raise ValueError("Invalid CloudWatcher timestamp")
    return datetime.strptime(text, "%Y-%m-%d %H:%M:%S")


def validate_sample(row):
    if None in row or None in row.values() or row.get("Cloud Condition") not in (*CONDITIONS, "Unknown"):
        raise ValueError("Invalid CloudWatcher row or condition")
    rain = str(row.get("Rain Condition", "")).strip().lower()
    if rain not in ("dry", "wet", "rain", "unknown"):
        raise ValueError("Invalid CloudWatcher rain condition")
    for field in ("Ambient Temperature", "Relative Humidity", "Wind Value"):
        value = str(row.get(field)).strip(" \t\r\n\v\f")
        if not DECIMAL.fullmatch(value) or not math.isfinite(float(value)):
            raise ValueError(f"Invalid CloudWatcher measurement: {field}")


def clock_offset(stamp):
    """Reject missing Rome wall times. Keep the first fold for ambiguous labels."""
    zone = ZoneInfo("Europe/Rome")
    local = stamp.replace(tzinfo=zone)
    if datetime.fromtimestamp(local.timestamp(), zone).replace(tzinfo=None) != stamp:
        raise ValueError("Invalid nonexistent CloudWatcher time")
    return local.utcoffset()


def summarize(rows):
    seconds = dict.fromkeys(CONDITIONS, 0)
    previous = None
    max_gap = 0
    reversed_clock = False
    for row in rows:
        stamp = sample_time(row)
        offset = clock_offset(stamp)
        state = row["Cloud Condition"]
        if state not in seconds:
            continue
        if previous:
            # Bridge only a forward clock change. A repeated hour without
            # offsets cannot establish another hour of classified coverage.
            advance = max(timedelta(), offset - previous[2])
            gap = int((stamp - previous[0] - advance).total_seconds())
            if gap <= 0:
                # Match the publisher: never overwrite the first classified
                # state at this wall time with a later, ambiguous occurrence.
                reversed_clock |= gap < 0
                continue
            max_gap = max(max_gap, gap)
            if not reversed_clock and 0 < gap < 60:
                seconds[previous[1]] += gap
        reversed_clock = False
        previous = (stamp, state, offset)
    if not sum(seconds.values()):
        raise ValueError("No classified weather intervals")
    # Match the historical importer. Unclassified CloudWatcher rows can
    # carry zero-filled sensor values or 999 even during warm nights.
    classified = [row for row in rows if row["Cloud Condition"] in seconds]
    temps = [float(row["Ambient Temperature"]) for row in classified]
    if any(not math.isfinite(t) or t == 999 for t in temps):
        raise ValueError("Invalid classified ambient temperature")
    humidity = [float(row["Relative Humidity"]) for row in classified]
    wind = [float(row["Wind Value"]) for row in classified]
    if any(not 0 <= h <= 100 for h in humidity):
        raise ValueError("Invalid classified relative humidity")
    if any(not math.isfinite(w) or w < 0 for w in wind):
        raise ValueError("Invalid classified wind speed")
    rain = {str(row.get("Rain Condition", "")).strip().lower() for row in rows}
    condition = next((state for state in ("rain", "wet", "dry") if state in rain), None)
    summary = {
        "start": rows[0]["Time"][:5],
        "end": rows[-1]["Time"][:5],
        "partial": len(classified) != len(rows) or max_gap >= 60 or rows[0]["Date"] == rows[-1]["Date"]
        or rows[0]["Cloud Condition"] not in seconds
        or rows[-1]["Cloud Condition"] not in seconds,
        "seconds": seconds,
        "min": min(temps),
        "max": max(temps),
        "humidity": round(mean(humidity)),
        "wind": round(mean(wind), 1),
    }
    if condition is not None:
        summary["rain_condition"] = condition
    return summary


def summarize_night(key, rows):
    """Apply the publisher's local [19:00, 06:00) window to an archived CSV."""
    start = datetime.strptime(key, "%Y%m%d").replace(hour=19)
    end = start + timedelta(hours=11)
    samples = []
    rollback = clock_offset(end) < clock_offset(start)
    uncertain = rollback
    for row in rows:
        stamp = sample_time(row)
        if start <= stamp < end:
            validate_sample(row)
            # Local timestamps have no UTC offset. Never claim complete coverage
            # after clock rollback, duplicate timestamps or out-of-order input.
            if samples and stamp <= samples[-1][0]:
                uncertain = True
            samples.append((stamp, row))
    # Sorting by wall time would interleave the two autumn sequences.
    if not rollback:
        samples.sort(key=lambda pair: pair[0])
    result = summarize([row for _, row in samples])
    stamps = [stamp for stamp, row in samples if row["Cloud Condition"] in CONDITIONS]
    result.update(start=stamps[0].strftime("%H:%M"), end=max(stamps).strftime("%H:%M"))
    if uncertain or (stamps[0] - start).total_seconds() >= 60 or (end - stamps[-1]).total_seconds() >= 60:
        result["partial"] = True
    return result


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate weather field: {key}")
        result[key] = value
    return result


def possible_minutes(night, text):
    """Return real instants for a local minute in the Rome observing window."""
    hour, minute = map(int, text.split(":"))
    if 6 <= hour < 19:
        return set()
    local = night.replace(hour=hour, minute=minute) + timedelta(days=int(hour < 6))
    zone = ZoneInfo("Europe/Rome")
    # Reject nonexistent spring minutes by round trip. Preserve both autumn folds.
    candidates = {local.replace(tzinfo=zone, fold=fold).timestamp() for fold in (0, 1)}
    return {stamp for stamp in candidates
            if datetime.fromtimestamp(stamp, zone).replace(tzinfo=None) == local}


def validate(key, summary):
    night = datetime.strptime(key, "%Y%m%d")
    for field in ("start", "end"):
        if not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", str(summary[field])):
            raise ValueError(f"Invalid weather time: {key}")
    seconds = summary["seconds"]
    if (type(summary["partial"]) is not bool or not isinstance(seconds, dict)
            or set(seconds) != set(CONDITIONS)
            or any(type(v) is not int or v < 0 for v in seconds.values())
            # The local 19:00-06:00 window can include one repeated hour.
            or not 0 < sum(seconds.values()) <= 12 * 3600):
        raise ValueError(f"Invalid weather duration or partial flag: {key}")
    if summary["partial"]:
        starts = possible_minutes(night, summary["start"])
        ends = possible_minutes(night, summary["end"])
        # Endpoints omit seconds. Even the widest possible interval cannot
        # exceed first minute :00 through last minute :59, gaps included.
        if not starts or not ends or sum(seconds.values()) > max(ends) + 59 - min(starts):
            raise ValueError(f"Inconsistent partial weather coverage: {key}")
    else:
        # Complete local coverage requires both edges within 59 seconds.
        # Subtract POSIX timestamps so Rome clock transitions count.
        start = night.replace(hour=19, tzinfo=ZoneInfo("Europe/Rome"))
        end = start + timedelta(hours=11)
        uncovered = end.timestamp() - start.timestamp() - sum(seconds.values())
        if (summary["start"] != "19:00" or summary["end"] != "05:59"
                or not 1 <= uncovered <= 118):
            raise ValueError(f"Inconsistent complete weather coverage: {key}")
    for field in ("min", "max", "humidity", "wind"):
        value = summary[field]
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f"Invalid weather measurement: {key} {field}")
    if (summary["min"] > summary["max"] or not 0 <= summary["humidity"] <= 100
            or summary["wind"] < 0):
        raise ValueError(f"Inconsistent weather measurements: {key}")


def read_summary(path):
    with path.open(encoding="utf-8") as file:
        summary = json.load(file, object_pairs_hook=unique_fields)
    fields = {"start", "end", "partial", "seconds", "min", "max", "humidity", "wind"}
    if (not isinstance(summary, dict) or set(summary) - {"rain_condition"} != fields
            or ("rain_condition" in summary and summary["rain_condition"] not in ("dry", "wet", "rain"))):
        raise ValueError(f"Invalid weather summary: {path.name}")
    validate(path.stem, summary)
    return summary


def archive_night(path, sessions):
    """Match both calendar dates to the owning session before reading samples."""
    session = path.parents[2].name
    if (path.name != f"CloudWatcher_{session}.csv" or
            not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}_[0-9]{4}-[0-9]{2}-[0-9]{2}", session)):
        raise ValueError(f"CloudWatcher file/session mismatch: {path.name}")
    start, end = (datetime.fromisoformat(day) for day in session.split("_"))
    if end < start:
        raise ValueError(f"Reversed CloudWatcher session: {session}")
    expected = (*start.date().isoformat().split("-")[:2], session, "raw", "weather")
    if path.parent.relative_to(sessions).parts != expected:
        raise ValueError(f"CloudWatcher partition mismatch: {path.name}")
    return start.date().isoformat().replace("-", "")


def collect_nights(root):
    nights = {}
    omitted = []
    for path in sorted((root / "data/sessions").glob("**/raw/weather/CloudWatcher_*.csv")):
        key = archive_night(path, root / "data/sessions")
        if key in nights:
            raise ValueError(f"Duplicate night: {key}")
        with path.open(encoding="utf-8-sig", newline="") as file:
            nights[key] = summarize_night(key, sample_reader(file))
        validate(key, nights[key])
    from_csv = set(nights)
    for path in sorted((root / "data/allsky-night-weather").glob("*.json")):
        if not re.fullmatch(r"[0-9]{8}", path.stem):
            raise ValueError(f"Invalid night file name: {path.name}")
        summary = read_summary(path)
        if path.stem not in nights and 999 in (summary["min"], summary["max"]):
            # No sample-level source. Schema v1 requires both extrema.
            omitted.append(path.stem)
            continue
        nights.setdefault(path.stem, summary)
    return nights, from_csv, omitted


def main():
    nights, _, omitted = collect_nights(ROOT)
    for key in omitted:
        print(f"::warning::Omitting {key}: CloudWatcher temperature sentinel, CSV required")
    output = ROOT / "docs/data/realtime/allsky-night-weather.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"schema_version": 1, "nights": nights}, allow_nan=False), encoding="utf-8")
    print(f"Published summaries for {len(nights)} nights")


if __name__ == "__main__":
    main()
