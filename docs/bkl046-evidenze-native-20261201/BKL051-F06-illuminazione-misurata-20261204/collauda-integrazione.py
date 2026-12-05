from copy import deepcopy
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

from illuminazione import SCHEMA, preflight

HERE = Path(__file__).parent
PRIOR = HERE.parent/"BKL051-F06-ingresso-calibrazione-controllata-20261204"
PINS = {"ingresso.py":"f39799ea50cb488c2f60e5027a1c5856fcaa4169a6cf5a44c6b04061fa21a818",
        "collauda.py":"73f3d219f1a1467eb8b42ace7bd2aefcd4dcf1aa3e3313585717e24d33737148"}
for name, expected in PINS.items():
    assert sha256((PRIOR/name).read_bytes()).hexdigest() == expected
fixtures = {"__file__": str(PRIOR/"collauda.py")}
exec(compile((PRIOR/"collauda.py").read_bytes(), fixtures["__file__"], "exec"), fixtures)
reader_file = fixtures["READER"]
reader_module = {"__file__": str(reader_file)}
raw = reader_file.read_bytes()
assert sha256(raw).hexdigest() == fixtures["PIN"]
exec(compile(raw, str(reader_file), "exec"), reader_module)

mon, clock = "e"*64, "f"*64
plan = dict(exposureSeconds=["1", "2", "3"], pairMaxSeparationSeconds=20, filter="Green",
            cameraIdentityAttestationSha256="a"*64, monitorCalibrationSha256=mon,
            monitorClockAttestationSha256=clock, maxMonitorIntervalSeconds="1",
            maxWithinExposureDriftPpm="100", maxWithinPairDifferencePpm="100",
            maxBetweenExposureSpanPpm="100")

def stamp(point):
    return point.isoformat().replace("+00:00", "Z")

with tempfile.TemporaryDirectory(prefix="f06-monitor-intake-", dir="O:/") as scratch:
    root = Path(scratch)
    sessions, logs = [], {}
    for index in range(2):
        levels, intervals = [], []
        for level in (1, 2, 3):
            levels.append(dict(seconds=str(level), flatPairs=[[fixtures["create"](root,index,level,"FLAT",j) for j in (0,1)]],
                               darkPairs=[[fixtures["create"](root,index,level,"DARK",j) for j in (0,1)]]))
            begin = datetime(2026, 12, 4, 8+index, level, tzinfo=timezone.utc)
            for i in range(level+1):
                intervals.append(dict(startUtc=stamp(begin+timedelta(seconds=i)),
                                      endUtc=stamp(begin+timedelta(seconds=i+1)), meanSignal="1000"))
        encoded = json.dumps(dict(schema=SCHEMA, monitorCalibrationSha256=mon, monitorClockAttestationSha256=clock,
                                  intervals=intervals), sort_keys=True).encode()
        digest = sha256(encoded).hexdigest()
        logs[digest] = encoded
        sessions.append(dict(levels=levels, cameraIdentityAttestationSha256="a"*64, illuminationLogSha256=digest))
    def run(rows=sessions, records=logs):
        return preflight(root, rows, plan, reader_module["header"], fixtures["VALIDATE"], records)
    result = run()
    assert result["headerPreflight"]["headersVerified"] == 24
    assert [row["flatsChecked"] for row in result["monitorResults"]] == [6, 6]
    with fixtures["reject"]("F06_LIGHT_LOG_MISSING"):
        run(records={})
    changed = deepcopy(sessions)
    changed[0]["levels"][0]["flatPairs"][0][0]["headerSha256"] = "b"*64
    with fixtures["reject"]("F06_HEADER_PIN"):
        run(rows=changed)
    changed = deepcopy(sessions)
    first, second = [row["illuminationLogSha256"] for row in changed]
    changed[0]["illuminationLogSha256"], changed[1]["illuminationLogSha256"] = second, first
    with fixtures["reject"]("F06_LIGHT_COVERAGE_GAP"):
        run(rows=changed)
with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    json.dump(dict(result=result, integrationRefusals=3, syntheticXisfHeaders=True),out,sort_keys=True,indent=2)
    out.write("\n")
