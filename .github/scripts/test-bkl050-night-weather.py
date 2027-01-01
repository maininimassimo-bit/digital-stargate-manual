"""Exercise CloudWatcher aggregation and the offline portion of the EAGLE publisher."""
import csv
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import shutil
import tempfile

root = Path(__file__).resolve().parents[2]
weather = runpy.run_path(str(root / ".github/scripts/generate-allsky-night-weather.py"))
publisher = (root / "scripts/telemetry/Publish-AllSkyNightWeather.ps1").read_text(encoding="utf-8-sig")
# Never run the checkout or publication steps, even on failure.
body = publisher[publisher.index("$culture ="):publisher.index("if ($Preview)")]
assert "Git-Checked" not in body and "$repo" not in body
rows = []
for time, condition, temp in [("19:00:00", "Clear", 0), ("19:00:05", "Unknown", 999),
                              ("19:00:10", "Unknown", 0), ("19:00:15", "Cloudy", 10)]:
    rows.append({"Date": "2026-08-14", "Time": time, "Cloud Condition": condition,
                 "Ambient Temperature": temp, "Relative Humidity": 50 if condition != "Unknown" else 90,
                 "Wind Value": 2 if condition != "Unknown" else 0, "Rain Condition": "Dry"})
summary = weather["summarize"](rows)
assert summary == dict(start="19:00", end="19:00", partial=True, min=0, max=10, humidity=50, wind=2,
                       rain_condition="dry", seconds=dict(Clear=15, Cloudy=0, Overcast=0))


def check_coverage(duration, key="20260814", **overrides):
    record = dict(summary, end="05:59", partial=False,
                  seconds=dict(Clear=duration, Cloudy=0, Overcast=0))
    weather["validate"](key, {**record, **overrides})


for hours, date_key in [(10, "20260328"), (11, "20260814"), (12, "20261024")]:
    check_coverage(hours * 3600 - 118, date_key)
    check_coverage(hours * 3600 - 1, date_key)
check_coverage(15, partial=True)
# Independently enumerate instants in UTC instead of resolving local wall times.
for key, minutes in (("20260814", 660), ("20260328", 600), ("20261024", 720)):
    night = datetime.strptime(key, "%Y%m%d")
    expected = {}
    for offset in range(15 * 60):
        instant = night.replace(hour=16, tzinfo=timezone.utc) + timedelta(minutes=offset)
        local = instant.astimezone(ZoneInfo("Europe/Rome"))
        if local.hour >= 19 or local.hour < 6:
            expected.setdefault(local.strftime("%H:%M"), set()).add(instant.timestamp())
    assert sum(map(len, expected.values())) == minutes
    for minute in range(1440):
        label = "%02d:%02d" % divmod(minute, 60)
        assert weather["possible_minutes"](night, label) == expected.get(label, set()), (key, label)
print("PASS: 4320 Rome wall times compared with UTC enumeration")

# Partial records keep minute precision. Allow both occurrences of a repeated hour.
for key, start, end, maximum in (
    ("20260814", "19:00", "19:00", 59),
    ("20260814", "23:59", "00:00", 119),
    ("20260814", "19:00", "05:59", 39599),
    ("20260328", "19:00", "05:59", 35999),
    ("20260328", "01:59", "03:00", 119),
    ("20261024", "19:00", "05:59", 43199),
    ("20261024", "02:59", "02:00", 119),
    ("20261024", "02:00", "02:00", 3659),
    ("20260814", "06:00", "06:01", 0),
    ("20260814", "18:59", "19:00", 0),
    ("20260814", "19:00", "06:00", 0),
    ("20260814", "04:00", "23:00", 0),
    ("20260328", "02:15", "03:30", 0),
    ("20260328", "01:30", "02:15", 0),
):
    fields = dict(key=key, start=start, end=end, partial=True)
    if maximum:
        check_coverage(maximum, **fields)
    try:
        check_coverage(maximum + 1, **fields)
    except ValueError as exc:
        assert "partial weather coverage" in str(exc)
    else:
        raise AssertionError(("Impossible partial weather coverage accepted", fields, maximum + 1))

for duration, fields in [(15, {}), (35990, {}), (43190, {}),
                         (39590, {"key": "20261024"}), (39590, {"key": "20260328"}),
                         (39481, {}), (39600, {}), (39590, {"start": "19:01"}),
                         (39590, {"end": "05:58"})]:
    try:
        check_coverage(duration, **fields)
    except ValueError as exc:
        assert "complete weather coverage" in str(exc)
    else:
        raise AssertionError("Inconsistent complete weather coverage accepted")


for invalid in [dict(min=True), dict(max=-1), dict(wind=-1), dict(humidity=101),
                dict(min=float("nan")), dict(start="24:00"), dict(partial=1),
                dict(seconds=dict(Clear=True, Cloudy=0, Overcast=0)), dict(seconds={})]:
    try:
        weather["validate"]("20260814", {**summary, **invalid})
    except ValueError:
        continue
    raise AssertionError(invalid)

with tempfile.TemporaryDirectory() as work:
    folder = Path(work)
    inputs = folder / "data/allsky-night-weather"
    inputs.mkdir(parents=True)
    file = inputs / "20260814.json"
    file.write_text(json.dumps({**summary, "max": 999}), encoding="utf8")
    weather["main"].__globals__["ROOT"] = folder
    weather["main"]()
    catalog = folder / "docs/data/realtime/allsky-night-weather.json"
    assert not json.loads(catalog.read_bytes())["nights"]
    file.write_text(json.dumps(summary), encoding="utf8")
    weather["main"]()
    assert json.loads(catalog.read_bytes())["nights"] == {"20260814": summary}
    # Exercise the actual CLI with a disposable repository and no live inputs.
    scripts = folder / ".github/scripts"
    scripts.mkdir(parents=True)
    cli = scripts / "recover-bkl050-night-weather.py"
    for name in (cli.name, "generate-allsky-night-weather.py"):
        shutil.copyfile(Path(__file__).with_name(name), scripts / name)
    # Preserve the last successful output if any subsequent input is ambiguous.
    previous = catalog.read_bytes()
    other = inputs / "20260815.json"
    valid = json.dumps(summary)
    for malformed in (
        valid.replace('"Clear": 15', '"Clear": 2147483648'),
        json.dumps({**summary, "seconds": dict(Clear=40, Cloudy=20, Overcast=0)}),
        json.dumps({**summary, "seconds": dict(Clear=43200, Cloudy=1, Overcast=0)}),
        valid.replace('"Clear": 15', '"Clear": 1, "Clear": 15'),
        '{"max": 999, ' + valid[1:],
    ):
        assert malformed != valid
        other.write_text(malformed, encoding="utf8")
        if malformed.count('"max"') > 1 or malformed.count('"Clear"') > 1:
            result = subprocess.run([sys.executable, str(cli), other.stem, str(other)],
                                    capture_output=True, text=True)
            assert result.returncode and "Duplicate weather field" in result.stderr and not result.stdout
        try:
            weather["main"]()
        except ValueError:
            assert catalog.read_bytes() == previous
        else:
            raise AssertionError(malformed)
    weather["validate"]("20261024", {**summary, "end": "05:59",
                                     "seconds": dict(Clear=40000, Cloudy=3199, Overcast=0)})
    script = folder / "fixture.ps1"
    script.write_text("""$ErrorActionPreference = 'Stop'
$start = [datetime]'2026-08-14T19:00:00'
$end = $start.AddHours(11)
$source = Join-Path $PSScriptRoot 'fixture.csv'
""" + body + "\n$json\n", encoding="utf-8-sig")
    importer = (root / "scripts/telemetry/Import-AllSkyNightWeather.ps1").read_text(encoding="utf-8-sig")
    calculation = importer[importer.index("$count=0;"):importer.index("# Validate all selected nights")]
    assert "Git-Checked" not in calculation and "Invoke-" not in calculation and "$checkout" not in calculation
    archive = folder / "archive.ps1"
    archive.write_text("""$ErrorActionPreference = 'Stop'
$inv = [Globalization.CultureInfo]::InvariantCulture
$csv = Get-Content (Join-Path $PSScriptRoot 'fixture.csv')
$header = $csv[0]
$all = @{'20260814'=[Collections.Generic.List[string]]::new([string[]]$csv[1..($csv.Length-1)])}
""" + calculation + "\n$pending['20260814']\n", encoding="utf-8-sig")
    imported = dict(summary)
    imported.pop("rain_condition")
    failures = []
    for field, value in [(None, None), ("Ambient Temperature", 999), ("Relative Humidity", -1),
                         ("Relative Humidity", 101), ("Wind Value", -1), ("Wind Value", "NaN"),
                         ("Relative Humidity", "Infinity"), ("Wind Value", "Infinity")]:
        samples = [dict(row) for row in rows]
        if field:
            samples[0][field] = value
        samples[1].update({"Wind Value": -1, "Relative Humidity": 101})
        try:
            actual = weather["summarize"](samples)
        except ValueError:
            assert field
        else:
            if field:
                failures.append(("Python", field, value))
            else:
                assert actual == summary
        with (folder / "fixture.csv").open("w", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(samples)
        for target in (script, archive):
            result = subprocess.run(["pwsh", "-NoProfile", "-File", str(target)], capture_output=True, text=True)
            if field:
                if not result.returncode or "Invalid classified" not in result.stderr:
                    failures.append((target.name, field, value))
            else:
                expected = imported if target == archive else summary
                assert result.returncode == 0 and json.loads(result.stdout) == expected, result
    assert not failures, failures
    # Exercise the actual write loop only in the isolated fixture directory.
    batch = folder / "batch.ps1"
    local = importer[importer.index("$count=0;"):importer.index("if($count){")]
    assert "Git-Checked" not in local and "Invoke-" not in local and "$checkout" not in local
    batch.write_text("""$ErrorActionPreference = 'Stop'
$inv = [Globalization.CultureInfo]::InvariantCulture
$folder = $PSScriptRoot
$all = @{}
foreach($key in '20260814','20260815'){
  $csv = Get-Content (Join-Path $folder "$key.csv")
  $header = $csv[0]
  $all[$key]=[Collections.Generic.List[string]]::new([string[]]$csv[1..($csv.Length-1)])
}
""" + local, encoding="utf-8-sig")
    for invalid in (True, False):
        for day in ("14", "15"):
            samples = [dict(row, Date="2026-08-" + day) for row in rows]
            if invalid and day == "15":
                samples[0]["Relative Humidity"] = 101
            with (folder / f"202608{day}.csv").open("w", newline="") as output:
                writer = csv.DictWriter(output, fieldnames=rows[0])
                writer.writeheader()
                writer.writerows(samples)
        result = subprocess.run(["pwsh", "-NoProfile", "-File", str(batch)], capture_output=True, text=True)
        if invalid:
            assert result.returncode and "Invalid classified" in result.stderr, result
            assert not list(folder.glob("*.json"))
        else:
            assert result.returncode == 0, result
            for day in ("14", "15"):
                assert json.loads((folder / f"202608{day}.json").read_bytes()) == imported
print("PASS: invalid second night writes nothing, two valid nights match")
print("PASS: Python and offline PowerShell, classified zero, sentinel, quarantine, restoration and invalid fields")


# An archived night with the same sentinel is an independent replay fixture.
recover = runpy.run_path(str(Path(__file__).with_name("recover-bkl050-night-weather.py")))["recover"]
evidence = root / "docs/project/evidence/BKL-050-CLOUDWATCHER-2026-12-21.json"
reference = json.loads(evidence.read_bytes())["changes"]["20260814"]
archive = next((root / "data/sessions/2026/08").glob("*/raw/weather/CloudWatcher_2026-08-14_*.csv"))
with archive.open("rb") as stream:
    replay = recover("20260814", stream, reference["before"])
assert replay["candidate"] == reference["after"] and replay["status"] == "review_required"
assert replay["rows"] == 3970 and replay["excluded"] == 34
assert replay["source_sha256"] == hashlib.sha256(archive.read_bytes()).hexdigest()

header = b"Date,Time,Cloud Condition,Rain Condition,Ambient Temperature,Relative Humidity,Wind Value"
first = b"2026-12-15,23:59:50,Clear,Dry,0,50,2"
bad = b"2026-12-15,23:59:55,Unknown,Unknown,999,50,2"
last = b"2026-12-16,00:00:05,Cloudy,Dry,10,50,2"
baseline = dict(summary, start="23:59", end="00:00", max=999)
sample = [first, bad, last]


def simulate(lines, before=baseline):
    return recover("20261215", (line + bytes([10]) for line in [header, *lines]), before)


assert simulate([first.replace(b"23:59:50", b"18:59:59"), *sample,
                 last.replace(b"00:00:05", b"06:00:00")])["candidate"] == dict(baseline, max=10)
for lines, before in [
    ([first, first, bad, last], baseline), ([bad, first, last], baseline),
    ([first, last], baseline), ([first, bad], baseline),
    ([first, bad.replace(b"Unknown,Unknown", b"Clear,Unknown"), last], baseline),
    ([first, bad, last.replace(b",50,", b",101,")], baseline),
    ([first, bad, last.replace(b",10,", b",nan,")], baseline),
    (sample, dict(baseline, wind=3)), (sample, dict(baseline, rain_condition="rain")),
    (sample, dict(baseline, max=10)), (sample, dict(baseline, partial=False)),
]:
    try:
        simulate(lines, before)
    except ValueError:
        continue
    raise AssertionError("Inconsistent recovery accepted")
# An excluded 999 masks errors in other temperatures in the historical extrema.
# A second Clear interval also leaves the duration totals unchanged.
for invalid_header in (header + b",Wind Value", header.replace(b"Date,", b"")):
    try:
        weather["sample_reader"]([invalid_header.decode()])
    except ValueError:
        continue
    raise AssertionError(invalid_header)
for extra in [
    b"2026-12-15 ,23:59:57,Clear,Rain,60,50,2",
    b"2026-12-15,23:59:57,Clear,Rian,60,50,2",
    b"2026-12-15,23:59:57,Clear,,60,50,2",
    b"2026-12-15,23:59:57,Clear,Dry,6_0,50,2",
    b"2026-12-15,23:59:57,Clear,Dry,60,5_0,2",
    b"2026-12-15,23:59:57,Clear,Dry,60,50,2.0_0",
    b"2026-12-15,23:59:57,Clear,Dry,60,50,2,extra",
    b"2026-12-15,23:59:57,clear,Dry,60,50,2",
    b"2026-12-15,23:59:57,Clear ,Dry,60,50,2",
    b"2026-12-15,23:59:57,Typo,Dry,60,50,2",
    b"2026-12-16,0:00:01,Unknown,Dry,60,50,2",
]:
    lines = [first, bad, extra, last]
    for check in (lambda: simulate(lines), lambda: weather["summarize_night"](
            "20261215", weather["sample_reader"](line.decode() for line in [header, *lines]))):
        try:
            check()
        except ValueError:
            continue
        raise AssertionError(extra)
valid = b"2026-12-15,23:59:57,Clear,Dry,+6.0e1, 50 ,2.00"
for state in ("Dry", "Wet", "Rain", "Unknown"):
    extra = valid.replace(b"Dry", state.encode())
    expected = "dry" if state == "Unknown" else state.lower()
    assert simulate([first, bad, extra, last], dict(baseline, rain_condition=expected))["candidate"]["rain_condition"] == expected
assert simulate([first, bad, valid, last])["candidate"]["max"] == 60
print("PASS: eleven ambiguous rows rejected by both paths and valid exponent accepted")
print("PASS: real August replay, synthetic midnight and window boundaries, 11 rejection cases")


night = weather["summarize_night"]


def observation(offset):
    instant = datetime(2026, 8, 14, 19) + timedelta(seconds=offset)
    return {**rows[-1], "Date": instant.date().isoformat(), "Time": instant.time().isoformat()}


def window(offsets):
    return night("20260814", [observation(t) for t in offsets])


# Synthetic local wall times, including a repeated hour and a forward jump.
grid = list(range(30, 39600, 30))
assert not window(grid)["partial"]
assert not window([59, *grid[1:-1], 39541])["partial"]
assert window(grid[1:])["partial"] and window(grid[:-1])["partial"]
assert window(grid[:10] + grid[11:])["partial"]
assert window(grid[:960] + grid[840:])["partial"]
assert window(grid[:840] + grid[960:])["partial"]
assert window(grid[:10] + grid[9:])["partial"]
assert window([0, *grid]) == window([-10, 0, *grid, 39600, 40000])
assert window([0, *grid])["seconds"]["Cloudy"] == 39570
try:
    window([-1, 39600])
except ValueError:
    pass
else:
    raise AssertionError("Outside-only samples produced a night")

with tempfile.TemporaryDirectory() as work:
    script = Path(work) / "compare.ps1"
    script.write_text("""param([string]$source, [string]$date)
$ErrorActionPreference = 'Stop'
$start = [datetime]::ParseExact($date, 'yyyyMMdd', [cultureinfo]::InvariantCulture).AddHours(19)
$end = $start.AddHours(11)
""" + body + "\n$json\n", encoding="utf-8-sig")
    # Generate true 30-second samples in UTC and drop the offsets like CloudWatcher.
    zone = ZoneInfo("Europe/Rome")
    for key, hours in (("20261024", 12), ("20260328", 10)):
        start = datetime.strptime(key, "%Y%m%d").replace(hour=19, tzinfo=zone).astimezone(timezone.utc)
        data = []
        for offset in range(30, hours * 3600, 30):
            local = (start + timedelta(seconds=offset)).astimezone(zone)
            data.append({**rows[-1], "Date": local.date().isoformat(), "Time": local.time().isoformat()})
        fixture = Path(work) / "fixture.csv"
        batch = Path(work) / "batch.ps1"
        batch.write_text("""$ErrorActionPreference = 'Stop'
$inv = [Globalization.CultureInfo]::InvariantCulture
$csv = Get-Content (Join-Path $PSScriptRoot 'fixture.csv')
$header = $csv[0]
$all = @{'KEY'=[Collections.Generic.List[string]]::new([string[]]$csv[1..($csv.Length-1)])}
""".replace("KEY", key) + calculation + f"\n$pending['{key}']\n", encoding="utf-8-sig")
        for mode in (("repeat", "missing") if hours == 12 else ("jump", "invalid")):
            samples = data.copy()
            if mode == "repeat":
                for i in range(959, 1079):
                    samples[i] = {**samples[i], "Cloud Condition": "Overcast", "Ambient Temperature": 16}
            if mode == "missing":
                samples = [row for i, row in enumerate(samples) if not 959 <= i < 1079]
            if mode == "invalid":
                samples.insert(839, {**samples[839], "Time": "02:30:00"})
            with fixture.open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=rows[-1])
                writer.writeheader()
                writer.writerows(samples)
            try:
                result = night(key, samples)
            except ValueError as exc:
                assert mode == "invalid" and "nonexistent" in str(exc), exc
            else:
                assert mode != "invalid"
                assert result["partial"] == (hours == 12), mode
                # Do not bridge the last first-fold state across a clock reversal.
                expected_seconds = min(hours, 11) * 3600 - 60 - (30 if mode == "repeat" else 0)
                assert sum(result["seconds"].values()) == expected_seconds
                if mode == "repeat":
                    assert result["seconds"]["Overcast"] == 0 and result["max"] == 16
                weather["validate"](key, result)
            for target in (batch, script):
                args = [] if target == batch else [str(fixture), key]
                run = subprocess.run(["pwsh", "-NoProfile", "-File", str(target), *args],
                                     capture_output=True, text=True)
                if mode == "invalid":
                    assert run.returncode and "nonexistent" in run.stderr, run
                else:
                    expected = dict(result)
                    if target == batch:
                        expected.pop("rain_condition")
                    assert not run.returncode and json.loads(run.stdout) == expected, (mode, run)
    print("PASS: real clock transitions simulated in Python and both offline PowerShell paths")

    for key in ("20260716", "20260810", "20260815", "20260929"):
        day = datetime.strptime(key, "%Y%m%d").date()
        path = next((root / f"data/sessions/{day:%Y/%m}").glob(f"*/raw/weather/CloudWatcher_{day}_*.csv"))
        with path.open(encoding="utf-8-sig", newline="") as stream:
            actual = night(key, csv.DictReader(stream))
        output = subprocess.run(["pwsh", "-NoProfile", "-File", str(script), str(path), key],
                                capture_output=True, text=True, check=True)
        assert actual == json.loads(output.stdout), (key, actual, output.stdout)
        assert actual["partial"] == (key == "20260810")
print("PASS: night boundaries, clock discontinuities and four archived CSVs against offline publisher")


# Exercise the real CLI against isolated copies. A rejected source must leave
# the prior output intact, even when a summary for the same night is available.
with tempfile.TemporaryDirectory() as work:
    base = Path(work)
    generator = base / ".github/scripts/generate-allsky-night-weather.py"
    generator.parent.mkdir(parents=True)
    shutil.copyfile(root / ".github/scripts" / generator.name, generator)
    output = base / "docs/data/realtime/allsky-night-weather.json"
    original = "2026-08-14_2026-08-15"
    for session, label in [
        (original, original),
        ("2026-08-15_2026-08-16", original),
        (original, "2026-08-14_2026-08-16"),
        (original, "2026-08-14"),
        ("2026-08-14_2026-08-32", "2026-08-14_2026-08-32"),
        ("2026-08-14_2026-08-13", "2026-08-14_2026-08-13"),
    ]:
        source = base / "data/sessions/2026/08" / session / "raw/weather" / f"CloudWatcher_{label}.csv"
        source.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(archive, source)
        result = subprocess.run([sys.executable, str(generator)], capture_output=True, text=True)
        if session == label == original:
            assert result.returncode == 0, result.stderr
            prior = output.read_bytes()
            summary = json.loads(prior)["nights"]["20260814"]
            alternative = base / "data/allsky-night-weather/20260814.json"
            alternative.parent.mkdir(parents=True)
            alternative.write_text(json.dumps(summary), encoding="utf-8")
        else:
            assert result.returncode != 0 and "ValueError" in result.stderr, (session, label)
            assert output.read_bytes() == prior
        source.unlink()
    print("PASS: archive identity, five rejected CSVs, previous catalog retained")

    # A misplaced CSV cannot override the JSON or count as recovered evidence.
    for partition in ("2026/07", "2025/08", "backup/2026/08", "2026/8", ""):
        source = base / "data/sessions" / partition / original / "raw/weather" / archive.name
        source.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(archive, source)
        result = subprocess.run([sys.executable, str(generator)], capture_output=True, text=True)
        assert result.returncode and "partition mismatch" in result.stderr, partition
        assert output.read_bytes() == prior
        source.unlink()
    alias = alternative.with_name("\u0662\u0660\u0662\u06660814.json")
    shutil.copyfile(alternative, alias)
    result = subprocess.run([sys.executable, str(generator)], capture_output=True, text=True)
    assert result.returncode and "Invalid night file name" in result.stderr, result.stderr
    assert output.read_bytes() == prior
    alias.unlink()
    assert weather["collect_nights"](base) == ({"20260814": summary}, set(), [])
print("PASS: five misplaced archives and Unicode date alias rejected, JSON fallback retained")
