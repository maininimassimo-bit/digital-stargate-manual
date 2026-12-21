"""Exercise CloudWatcher aggregation and the offline portion of the EAGLE publisher."""
import csv
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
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
    script = folder / "fixture.ps1"
    script.write_text("""$ErrorActionPreference = 'Stop'
$start = [datetime]'2026-08-14T19:00:00'
$end = $start.AddHours(11)
$source = Join-Path $PSScriptRoot 'fixture.csv'
""" + body + "\n$json\n", encoding="utf-8-sig")
    for invalid in (False, True):
        if invalid:
            rows[0]["Ambient Temperature"] = 999
            try:
                weather["summarize"](rows)
            except ValueError:
                pass
            else:
                raise AssertionError("Classified sentinel accepted")
        with (folder / "fixture.csv").open("w", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
        result = subprocess.run(["pwsh", "-NoProfile", "-File", str(script)], capture_output=True, text=True)
        if invalid:
            assert result.returncode and "Invalid classified" in result.stderr, result
        else:
            assert result.returncode == 0 and json.loads(result.stdout) == summary, result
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
print("PASS: real August replay, synthetic midnight and window boundaries, 11 rejection cases")
