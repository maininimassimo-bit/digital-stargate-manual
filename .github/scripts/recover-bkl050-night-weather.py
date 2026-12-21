"""Read-only rehearsal of a quarantined EAGLE night from a stable CloudWatcher export."""
import argparse
import csv
from datetime import datetime, timedelta
import hashlib
import json
import math
from pathlib import Path
import runpy
from statistics import mean

weather = runpy.run_path(str(Path(__file__).with_name("generate-allsky-night-weather.py")))
METRICS = ("Ambient Temperature", "Relative Humidity", "Wind Value")


def recover(key, source, baseline):
    weather["validate"](key, baseline)
    if 999 not in (baseline["min"], baseline["max"]):
        raise ValueError("Baseline is not quarantined")
    start = datetime.strptime(key, "%Y%m%d").replace(hour=19)
    end = start + timedelta(hours=11)
    rows = []
    previous = None
    digest = hashlib.sha256()

    def lines():
        for number, line in enumerate(source):
            digest.update(line)
            yield line.decode("utf-8" if number else "utf-8-sig")

    reader = csv.DictReader(lines(), strict=True)
    fields = reader.fieldnames or []
    required = {"Date", "Time", "Cloud Condition", "Rain Condition", *METRICS}
    if not required.issubset(fields) or len(set(fields)) != len(fields):
        raise ValueError("Invalid CSV header")
    dates = {start.date().isoformat(), end.date().isoformat()}
    for row in reader:
        if row["Date"] not in dates:
            continue
        stamp = datetime.strptime(row["Date"] + " " + row["Time"], "%Y-%m-%d %H:%M:%S")
        if not start <= stamp < end:
            continue
        if previous is not None and stamp <= previous:
            raise ValueError("Duplicate or unordered sample")
        previous = stamp
        if None in row or None in row.values() or any(not math.isfinite(float(row[k])) for k in METRICS):
            raise ValueError("Invalid CSV sample")
        if row["Cloud Condition"] in weather["CONDITIONS"] and (
                not 0 <= float(row["Relative Humidity"]) <= 100 or float(row["Wind Value"]) < 0):
            raise ValueError("Invalid classified measurement")
        rows.append(row)
    valid = [row for row in rows if row["Cloud Condition"] in weather["CONDITIONS"]]
    if len(valid) < 2:
        raise ValueError("Insufficient classified samples")
    candidate = weather["summarize"](rows)
    # EAGLE measures window endpoints on classified samples, unlike the archive.
    candidate.update(start=valid[0]["Time"][:5], end=valid[-1]["Time"][:5])
    if len(valid) == len(rows):
        raise ValueError("No rejected samples in quarantined night")
    weather["validate"](key, candidate)
    # Reproduce the pre-fix publisher, which included unclassified rows in all four metrics.
    temps = [float(row[METRICS[0]]) for row in rows]
    original = dict(candidate, min=min(temps), max=max(temps),
                    humidity=round(mean(float(row[METRICS[1]]) for row in rows)),
                    wind=round(mean(float(row[METRICS[2]]) for row in rows), 1))
    if original != baseline:
        raise ValueError("Historical aggregate mismatch")
    return dict(night=key, source_sha256=digest.hexdigest(),
                rows=len(rows), excluded=len(rows)-len(valid), original=original,
                candidate=candidate, status="review_required")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("night", type=lambda x: datetime.strptime(x, "%Y%m%d").strftime("%Y%m%d"))
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    path = weather["ROOT"] / "data/allsky-night-weather" / (args.night + ".json")
    with args.csv.open("rb") as source:
        report = recover(args.night, source, json.loads(path.read_bytes()))
    print(json.dumps(report, indent=2, allow_nan=False))
