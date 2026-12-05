"""Exercise the full pinned-XISF, illumination and gain path."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
FIXTURE = ROOT.parent/"BKL051-F06-lettura-pixel-controllata-20261204"/"collauda.py"
assert sha256(FIXTURE.read_bytes()).hexdigest() == "b1fab8f1456787deb0aaff0f36e5530b3fce7f797901016daFD471ede60922dd".lower()
mod = runpy.run_path(str(ROOT/"ingresso.py"))["modules"]()
monitor = mod["monitor"]


def packaged(path, data):
    raw = json.dumps(data, sort_keys=True).encode()
    path.write_bytes(raw)
    return sha256(raw).hexdigest()


def make_logs(directory, sessions, plan):
    directory.mkdir()
    for i, session in enumerate(sessions):
        samples = []
        for level in session["levels"]:
            level["matchedDarkPairByFlat"] = [0]
            seconds = int(level["seconds"])
            start = datetime(2026, 12, 4, 8+i, seconds, tzinfo=timezone.utc)
            for sec in range(-1, seconds+2):
                first, last = (start+timedelta(seconds=s) for s in (sec, sec+1))
                samples.append(dict(startUtc=first.isoformat().replace("+00:00", "Z"),
                                    endUtc=last.isoformat().replace("+00:00", "Z"),
                                    lowerSignal="999.99", upperSignal="1000.01"))
        doc = dict(schema=monitor["SCHEMA"], intervals=samples,
                   maxClockOffsetSeconds=plan["maxClockOffsetSeconds"],
                   **{key: plan[key] for key in monitor["BINDINGS"]})
        raw = json.dumps(doc, sort_keys=True).encode()
        pin = sha256(raw).hexdigest()
        session["illuminationLogSha256"] = pin
        (directory/f"{pin}.json").write_bytes(raw)


def exercise(numpy_dir):
    fixture = runpy.run_path(str(FIXTURE))
    with tempfile.TemporaryDirectory(prefix="f06-pin-monitor-gain-") as directory:
        stage = Path(directory)
        raw, logs = stage/"originals", stage/"monitor"
        raw.mkdir()
        sessions = fixture["generate"](raw)
        plan = dict(exposureSeconds=["1", "2", "3"], pairMaxSeparationSeconds=20,
                    filter="Green", cameraIdentityAttestationSha256="a"*64,
                    maxMatchedFlatDarkSeconds="10", maxPairGainRelativeSpan="0.0025",
                    maxClockOffsetSeconds="0.1", maxMonitorIntervalSeconds="1", maxRegionalGainGap="0.04",
                    maxWithinExposureDriftPpm="30", maxWithinPairDifferencePpm="30",
                    maxBetweenExposureSpanPpm="30",
                    **dict(zip(monitor["BINDINGS"], ("4"*64, "5"*64, "6"*64), strict=True)))
        make_logs(logs, sessions, plan)

        def run(name, roster=sessions, monitor_dir=logs, wrong_plan=False, config=plan):
            plan_file, session_file = stage/"plan.json", stage/"sessions.json"
            a, b = packaged(plan_file, config), packaged(session_file, roster)
            out = stage/f"{name}.json"
            if wrong_plan:
                a = "0"*64
            command = [sys.executable, "-I", "-S", "-B", str(ROOT/"ingresso.py"), "--root", str(raw),
                       "--plan", str(plan_file), "--plan-sha256", a, "--sessions", str(session_file),
                       "--sessions-sha256", b, "--monitor-dir", str(monitor_dir),
                       "--numpy-dir", str(numpy_dir), "--out", str(out)]
            return subprocess.run(command, capture_output=True, timeout=90), out

        complete, out = run("complete")
        if complete.returncode:
            raise RuntimeError(complete.stderr.decode(errors="replace"))
        measurement = json.loads(out.read_bytes())
        assert len(measurement["files"]) == 24
        assert [len(row["pairs"]) for row in measurement["sessions"]] == [3, 3]
        for s in measurement["sessions"]:
            for row in s["pairs"]:
                lo, hi = (Fraction(row["gain"][k]) for k in (
                    "gainLowerADUPerElectron", "gainUpperADUPerElectron"))
                assert row["armGapsMicros"] == [10_000_000, 10_000_000]
                assert Fraction("1.59") < lo <= hi < Fraction("1.61")

        assert measurement["spatialCounts"] == dict(WITHIN_FOR_ALL_RATIOS=54,
            OUTSIDE_FOR_ALL_RATIOS=0, INCONCLUSIVE_OVER_RATIO_RANGE=0)
        assert measurement["allSpatialChecksWithinPlan"]
        strict, strict_output = run("strict-region", config=dict(plan, maxRegionalGainGap="0.00001"))
        if strict.returncode:
            raise RuntimeError(strict.stderr.decode(errors="replace"))
        strict_data = json.loads(strict_output.read_bytes())
        assert not strict_data["allSpatialChecksWithinPlan"]
        assert sum(strict_data["spatialCounts"].values()) == 54
        for seq, alt in zip(measurement["sessions"], strict_data["sessions"], strict=True):
            for full, updated in zip(seq["pairs"], alt["pairs"], strict=True):
                assert full["gain"] == updated["gain"]
                assert all(x["deltaLower"] == y["deltaLower"] and x["deltaUpper"] == y["deltaUpper"]
                           for x,y in zip(full["spatialGain"]["regions"], updated["spatialGain"]["regions"],
                                          strict=True))

        def reject(name, reason, **settings):
            job, report = run(name, **settings)
            assert job.returncode != 0 and not report.exists(), (name, job.stdout)
            assert reason in job.stderr.decode(errors="replace"), (name, job.stderr)

        swapped = deepcopy(sessions)
        swapped[0]["levels"][0]["darkPairs"][0].reverse()
        reject("wrong-arm", "F06_JOIN_DARK_ARM_TOO_FAR", roster=swapped)
        curved = deepcopy(sessions)
        curved[0]["levels"][0]["matchedDarkPairByFlat"] = [1]
        reject("wrong-pair", "F06_JOIN_DARK_BIJECTION", roster=curved)
        reject("wrong-plan", "F06_JOIN_INPUT_PIN", wrong_plan=True)
        reject("missing-monitor", "F06_JOIN_MONITOR_MISSING", monitor_dir=stage/"missing")
        first = raw/sessions[0]["levels"][0]["flatPairs"][0][0]["relative"]
        with first.open("r+b") as f:
            f.seek(-1, 2)
            v = f.read(1)
            f.seek(-1, 2)
            f.write(bytes([v[0] ^ 1]))
        reject("altered-frame", "F06_INPUT_PIN")
    return dict(integration=measurement, strictSpatialCounts=strict_data["spatialCounts"], refusals=5, syntheticFullSizeXisf=True)


if __name__ == "__main__":
    report = exercise(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False), file=out)
    print(json.dumps(dict(files=len(report["integration"]["files"]),
                          pairs=sum(len(s["pairs"]) for s in report["integration"]["sessions"]),
                          refusals=report["refusals"])))
