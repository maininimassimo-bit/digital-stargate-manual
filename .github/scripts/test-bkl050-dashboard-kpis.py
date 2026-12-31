"""Reconcile dashboard cards with the governed CSVs without importing the renderer."""
import csv
import hashlib
import html
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal as D
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
HISTORY = ROOT / "data/analytics/history"


def read(name):
    with (HISTORY / (name + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def totals(rows, key, field):
    result = Counter()
    for row in rows:
        result[row[key]] += D(row[field])
    return result


def verify_boundary(end):
    log = ROOT / "data/sessions/2026/10/2026-10-13_2026-10-14/raw/nina/20261012-144703-3.2.0.9001.10268-202610.log"
    lines = log.read_text(encoding="utf-8-sig").splitlines()
    stamps = []
    for line, marker in [(2197, "Starting Exposure - Exposure Time: 600s"),
                         (2198, "Finishing Category: Fotocamera, Item: TakeExposure, ExposureTime 600"),
                         (2210, "_0055_2026-10-14_05-58-37_")]:
        record = lines[line - 1]
        require(marker in record, "boundary event")
        stamps.append(datetime.fromisoformat(record.split("|")[0]).replace(tzinfo=ZoneInfo("Europe/Rome")))
    require(stamps[0] < end < stamps[1] < stamps[2], "boundary order")
    return [t.isoformat() for t in (stamps[0], end.astimezone(ZoneInfo("Europe/Rome")), *stamps[1:])]


def check_months(page, sessions):
    groups = {}
    for row in sessions:
        key = datetime.fromisoformat(row["session_start"]).strftime("%Y-%m")
        groups.setdefault(key, []).append(row)
    cards = re.findall(r'<article aria-labelledby="month-(\d{4}-\d\d)">(.*?)</article>', page, re.S)
    require([key for key, _ in cards] == sorted(groups), "month sequence")
    for key, body in cards:
        rows = groups[key]
        hours = sum(D(row["integration_hours"]) for row in rows)
        duration = sum(D(row["duration_hours"]) for row in rows)
        efficiency = 100 * hours / duration if duration else D(0)
        count = "1 sessione" if len(rows) == 1 else f"{len(rows)} sessioni"
        require(f"data-month-count>{count}</span>" in body, "session count " + key)
        for pattern, amount, digits in [
            (r'data-month-hours>([\d.,]+) h di integrazione', hours, 2),
            (r'aria-valuetext="([\d.,]+)%"', efficiency, 1),
        ]:
            match = re.findall(pattern, body)
            require(len(match) == 1 and D(match[0].replace(".", "").replace(",", ".")) ==
                    round(amount, digits), "month value " + key)


def check_duration(row, directory, manifest, edges):
    sid = row["session_id"]
    path = directory / "normalized/session-metrics.json"
    require(path.relative_to(ROOT).as_posix() == row["source_metrics_path"], "metrics path " + sid)
    metrics = json.loads(path.read_bytes())
    require(metrics["session_id"] == manifest["session_id"] == sid, "duration identity " + sid)
    sqm = metrics.get("sqm") or {}
    if sqm.get("start") or sqm.get("end"):
        source = "sqm"
        require(bool(sqm.get("start") and sqm.get("end")), "partial SQM interval " + sid)
        expected = [sqm["start"], sqm["end"]]
    else:
        source = "conventional"
        first, last = sid.split("_")
        expected = [first + "T18:00:00", last + "T07:00:00"]
    require(expected == [row["session_start"], row["session_end"]], "duration source " + sid)
    edges = [t.astimezone(timezone.utc) for t in edges]
    seconds = (edges[1] - edges[0]).total_seconds()
    require(seconds > 0 and abs(D(str(seconds)) - D(row["duration_hours"]) * 3600) <= D("0.18"),
            "duration rounding " + sid)
    bounds = [datetime.fromisoformat(manifest[k]) for k in ("start_local", "end_local")]
    zone = ZoneInfo(manifest["timezone_id"])
    bounds = [(t if t.tzinfo else t.replace(tzinfo=zone)).astimezone(timezone.utc) for t in bounds]
    require(bounds[1] > bounds[0], "manifest bounds " + sid)
    return source, int((bounds[1] - bounds[0]).total_seconds()), edges != bounds


def reconcile_saves(exposures):
    """Account for every save in the source logs, including logs with no CSV rows."""
    exported = {(r["log_path"], int(r["line_number"])) for r in exposures}
    require(len(exported) == len(exposures), "duplicate exported save")
    counts = Counter()
    sessions = ROOT / "data/sessions"
    logs = set()
    for path in sessions.rglob("manifest.json"):
        manifest = json.loads(path.read_bytes())
        zone = ZoneInfo(manifest["timezone_id"])
        start, end = [datetime.fromisoformat(manifest[key])
                      for key in ("start_local", "end_local")]
        start, end = [dt.replace(tzinfo=zone) if dt.tzinfo is None else dt.astimezone(zone)
                      for dt in (start, end)]
        require(start < end, "invalid manifest window")
        declared = {entry["path"].replace("\\", "/") for entry in manifest["files"]}
        expected = {name for name in declared if name.startswith("raw/nina/") and name.endswith(".log")}
        actual = list((path.parent / "raw/nina").rglob("*.log"))
        require(expected == {p.relative_to(path.parent).as_posix() for p in actual}, "NINA log inventory")
        for log in actual:
            require(log.resolve() == log and log.relative_to(path.parent).as_posix() in declared,
                    "undeclared NINA log")
            logs.add(log)
            relative = log.relative_to(ROOT).as_posix()
            for number, line in enumerate(log.read_text(encoding="utf-8-sig").splitlines(), 1):
                prefix, marker, image = line.partition("Saved image to ")
                if not marker:
                    continue
                stamp = datetime.fromisoformat(prefix.split("|")[0])
                require(stamp.tzinfo is None, "review NINA timezone")
                stamp = stamp.replace(tzinfo=zone)
                key = relative, number
                if not start <= stamp < end:
                    counts["outside_session_rejections"] += 1
                elif re.search(r"\\NINA\\PlateSolver\\[a-z0-9]{8}\.[a-z0-9]{3}\.fits$", image.strip(), re.I):
                    counts["invalid_filename_rejections"] += 1
                else:
                    require(key in exported, "unexplained NINA omission")
                    exported.remove(key)
                    counts["accepted_exposures"] += 1
    require(not exported, "unexpected NINA export")
    require(logs == set(sessions.glob("**/raw/nina/**/*.log")), "orphan NINA log")
    counts["saved_image_events"] = sum(counts.values())
    counts["nina_logs_scanned"] = len(logs)
    metrics = json.loads((HISTORY / "target-metrics-quality.json").read_bytes())["metrics"]
    for field in ("accepted_exposures", "saved_image_events", "nina_logs_scanned",
                  "outside_session_rejections", "invalid_filename_rejections",
                  "invalid_timestamp_rejections", "read_errors", "manifest_errors", "duplicates_removed"):
        require(metrics[field] == counts[field], "NINA quality count " + field)
    return dict(counts)


def check_saved_images(exposures):
    """Trace each exported row to a declared NINA log, without opening image paths."""
    logs = {}
    seen = set()
    for row in exposures:
        sid = row["session_id"]
        require(re.fullmatch(r"\d{4}-\d\d-\d\d_\d{4}-\d\d-\d\d", sid), "NINA session")
        folder = ROOT / "data/sessions" / sid[:4] / sid[5:7] / sid
        relative = row["log_path"]
        name = relative.split("/")[-1]
        require(re.fullmatch(r"[\w.-]+\.log", name) and
                relative == (folder / "raw/nina" / name).relative_to(ROOT).as_posix(), "NINA path")
        if relative not in logs:
            manifest = json.loads((folder / "manifest.json").read_bytes())
            require(manifest["session_id"] == sid and any(
                entry["path"].replace("\\", "/") == "raw/nina/" + name
                for entry in manifest["files"]), "NINA manifest")
            path = ROOT / relative
            require(path.resolve() == path, "NINA linked path")
            logs[relative] = (ZoneInfo(manifest["timezone_id"]),
                              path.read_text(encoding="utf-8-sig", errors="replace").splitlines())
        zone, lines = logs[relative]
        index = int(row["line_number"]) - 1
        require(0 <= index < len(lines) and (relative, index) not in seen, "NINA line")
        seen.add((relative, index))
        prefix, separator, image = lines[index].partition("Saved image to ")
        stamp = datetime.fromisoformat(row["timestamp"])
        require(separator and image.strip() == row["image_path"] and
                image.strip().split("\\")[-1] == row["filename"], "NINA image")
        local = datetime.fromisoformat(prefix.split("|")[0]).replace(tzinfo=zone)
        require(stamp.isoformat() == local.isoformat(), "NINA timestamp")
        frame, binning, seconds, gain, offset, rest = row["filename"].split("_", 5)
        require((frame, binning, gain, offset) == tuple(row[k] for k in
                ("frame_type", "binning", "gain", "offset")) and seconds.endswith("s") and
                D(seconds[:-1]) == D(row["exposure_seconds"]) and
                rest.startswith(row["target_name"] + "_"), "NINA attributes")
    return len(logs)


def reconcile(page):
    require(page.count("data-executive-duration") == 1 and
            "durata totale delle sessioni registrata nello storico" in page and
            "#ricalcolo-analytics-di-luglio-2026" in page, "Duration explanation")
    sessions, configs, targets, exposures = map(
        read, ("sessions", "configuration-summary", "targets", "target-exposures")
    )
    ids = {s["session_id"]: s for s in sessions}
    require(len(ids) == len(sessions) and "" not in ids, "duplicate or missing session")
    require(len({e["image_path"] for e in exposures}) == len(exposures), "duplicate image")
    require(Counter(s["configuration_id"] or "UNKNOWN" for s in sessions) ==
            Counter({c["configuration_id"]: int(c["session_count"]) for c in configs})
            and len({c["configuration_id"] for c in configs}) == len(configs), "config counts")
    require("somma degli intervalli dello storico" in page and "integrazione / durata storica" in page
            and "(SQM)" in page and "intervallo convenzionale" in page, "Duration sources")
    sources = Counter()
    manifest_seconds = differences = 0
    windows = {}
    for sid, row in ids.items():
        directory = ROOT / "data/sessions" / sid[:4] / sid[5:7] / sid
        manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8-sig"))
        zone = ZoneInfo(manifest["timezone_id"])
        edges = [datetime.fromisoformat(row[k]) for k in ("session_start", "session_end")]
        windows[sid] = [dt if dt.tzinfo else dt.replace(tzinfo=zone) for dt in edges]
        source, seconds, different = check_duration(row, directory, manifest, windows[sid])
        sources[source] += 1
        manifest_seconds += seconds
        differences += different
    # Analytics also indexes saved Snapshot events outside sessions.csv.
    snapshots = {"2026-10-18_2026-10-19": 11, "2026-10-26_2026-10-27": 2962,
                 "2026-11-07_2026-11-08": 3328}
    extra = [e for e in exposures if e["session_id"] not in ids]
    require(Counter(e["session_id"] for e in extra) == snapshots and
            all(e["target_name"] == "Snapshot" for e in extra), "Snapshot inventory")
    require("6.301 immagini Snapshot di 3 notti assenti dallo storico" in page, "Snapshot note")
    for sid in snapshots:
        directory = ROOT / "data/sessions" / sid[:4] / sid[5:7] / sid
        manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8-sig"))
        require(manifest["session_id"] == sid and manifest["report_status"] == "COMPLETE",
                "Snapshot manifest")
        windows[sid] = [datetime.fromisoformat(manifest[k]) for k in ("start_local", "end_local")]
    for e in exposures:
        start, end = windows[e["session_id"]]
        stamp = datetime.fromisoformat(e["timestamp"])
        require(start <= stamp <= end and (e["session_id"] in ids or stamp < end), "save outside session")
    def grouped(rows, detail):
        counts, seconds = Counter(), Counter()
        for row in rows:
            key = row["session_id"], row["target_name"], row["filter_name"]
            counts[key] += 1 if detail else int(row["image_count"])
            seconds[key] += D(row["exposure_seconds" if detail else "integration_seconds"])
        return counts, seconds
    require(grouped(exposures, True) == grouped(targets, False), "target grouping")
    summary = read("target-summary")
    require(grouped(exposures, True) == grouped(summary, False), "target summary totals")
    times = {}
    for row in exposures:
        key = row["session_id"], row["target_name"], row["filter_name"]
        times.setdefault(key, []).append(datetime.fromisoformat(row["timestamp"]))
    require(len(times) == len(summary), "target summary groups")
    for row in summary:
        stamps = times[row["session_id"], row["target_name"], row["filter_name"]]
        require((min(stamps), max(stamps)) == tuple(datetime.fromisoformat(row[field])
                for field in ("first_timestamp", "last_timestamp")), "target summary times")
    by_session = totals(targets, "session_id", "integration_seconds")
    images = Counter(e["session_id"] for e in exposures)
    gaps = {}
    for sid, row in ids.items():
        delta = D(row["integration_hours"]) * 3600 - by_session[sid]
        frames = int(row["light_completed"]) - images[sid]
        # Hours in the session CSV are rounded to four decimal places.
        if frames or abs(delta) > D("0.18"):
            gaps[sid] = [frames, round(delta)]
    require(gaps == {"2026-10-13_2026-10-14": [1, 600]}, f"review session gaps {gaps}")
    boundary = verify_boundary(windows["2026-10-13_2026-10-14"][1])

    def values(field):
        return [D(s[field]) for s in sessions if s[field].strip()]
    def average(field):
        items = values(field)
        return sum(items) / len(items)
    duration = sum(values("duration_hours"))
    integration = sum(values("integration_hours"))
    complete = sum(values("light_completed"))
    failed = sum(values("light_failed"))
    severity = Counter(s["severity"] for s in sessions)
    require(set(severity) <= {"GREEN", "YELLOW", "RED"}, "unknown severity")
    objects = totals(exposures, "target_name", "exposure_seconds")
    filters = totals(exposures, "filter_name", "exposure_seconds")
    expected = {
        "Sessioni": (len(ids), 0, ""),
        "Durata totale": (duration, 1, " h"),
        "Integrazione sessioni": (integration, 1, " h"),
        "Efficienza": (100 * integration / duration, 1, "%"),
        "Completamento medio": (average("completion_pct"), 1, "%"),
        "RMS medio": (average("rms_total_arcsec"), 2, "\u2033"),
        "Successo frame": (100 * complete / (complete + failed), 1, "%"),
        "Meteo SAFE full-window medio": (average("weather_safe_pct"), 1, "%"),
        "Autofocus": (sum(values("autofocus_count")), 0, ""),
        "Dithering": (sum(values("dither_count")), 0, ""),
        "Configurazioni": (len(configs), 0, ""),
        "Target distinti": (len(objects), 0, ""),
        "Immagini target": (len(exposures), 0, ""),
        "Integrazione target": (sum(objects.values()) / 3600, 2, " h"),
        "Sessioni target": (len(images), 0, ""),
        "Target principale": max(objects, key=objects.get),
        "Filtro principale": max(filters, key=filters.get),
        "Ultimo target": max(exposures, key=lambda e: datetime.fromisoformat(e["timestamp"]))["target_name"],
    }
    for level in ("GREEN", "YELLOW", "RED"):
        expected["Sessioni " + level] = severity[level], 0, ""
    pairs = re.findall(r'dsg-kpi-label">([^<]+)</div>\s*<div class="dsg-kpi-value">([^<]+)</div>', page)
    require(len(pairs) == len(expected) and set(dict(pairs)) == set(expected), "card labels")
    for label, field in [("Completamento medio", "completion_pct"), ("RMS medio", "rms_total_arcsec")]:
        card = page.split('dsg-kpi-label">' + label + '</div>', 1)[1].split('</article>', 1)[0]
        note = f'Sessioni con dati: {len(values(field))} su {len(sessions)}'
        require(f'dsg-kpi-note">{note}</div>' in card, label + " coverage")
    require("data-executive-coverage" in page and "salvate entro la finestra" in page, "catalog scope")
    for label, raw in pairs:
        value = html.unescape(raw)
        spec = expected[label]
        if isinstance(spec, str):
            require(value == spec, label)
        else:
            amount, digits, unit = spec
            number = value.removesuffix(unit)
            require(value.endswith(unit) and re.fullmatch(r"\d{1,3}(?:\.\d{3})*(?:,\d+)?", number), label)
            actual = D(number.replace(".", "").replace(",", "."))
            require(actual == round(amount, digits), f"{label}: {actual} vs {amount}")
    check_months(page, sessions)
    digest = hashlib.sha256(json.dumps([sessions, configs, targets], sort_keys=True).encode()).hexdigest()
    require(re.findall(r'data-snapshot="([^"]+)"', page) == [digest], "CSV version")
    return dict(durationSources=dict(sources), differingIntervals=differences,
                historyHours=str(duration), manifestSeconds=manifest_seconds, cards=len(pairs), sessions=len(ids), completed=int(complete), images=len(exposures),
                gaps=gaps, boundary=boundary, snapshot=digest, rmsSamples=len(values("rms_total_arcsec")),
                completionSamples=len(values("completion_pct")))


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs/analytics/dashboard.md"
    page = path.read_text(encoding="utf8")
    result = reconcile(page)
    rows = read("target-exposures")
    result["ninaLogs"] = check_saved_images(rows)
    result["summaryGroups"] = len(read("target-summary"))
    result["saveInventory"] = reconcile_saves(rows)
    sample = rows[0]
    for label, changed in [
        ("unexplained NINA omission", rows[1:]),
        ("duplicate exported save", rows + [sample]),
        ("unexpected NINA export", rows + [dict(sample, line_number="0")]),
    ]:
        try:
            reconcile_saves(changed)
        except ValueError as exc:
            require(str(exc) == label, "unexpected inventory failure")
        else:
            raise ValueError("undetected mutation " + label)
    result["inventoryMutationsDetected"] = 3
    for label, change in [
        ("NINA path", {"log_path": "../untrusted.log"}),
        ("NINA line", {"line_number": "0"}),
        ("NINA image", {"image_path": "different"}),
        ("NINA timestamp", {"timestamp": "2000-01-01T00:00:00+00:00"}),
        ("NINA attributes", {"exposure_seconds": "-1"}),
    ]:
        try:
            check_saved_images([dict(sample, **change)])
        except ValueError as exc:
            require(str(exc) == label, "unexpected NINA failure")
        else:
            raise ValueError("undetected mutation " + label)
    result["ninaMutationsDetected"] = 5
    for label, marker in [("Duration sources", "somma degli intervalli"), ("Duration explanation", "durata totale"), ("Sessioni", 'dsg-kpi-label">Sessioni</div><div class="dsg-kpi-value">'),
                          ("Snapshot note", "6.301 immagini Snapshot"), ("CSV version", 'data-snapshot="')]:
        try:
            reconcile(page.replace(marker, marker + "9", 1))
        except ValueError as exc:
            require(str(exc).startswith(label), "unexpected failure mode")
        else:
            raise ValueError("undetected mutation " + label)
    result["mutationsDetected"] = 5
    print(json.dumps(result, indent=2))
