from hashlib import sha256
import json
from pathlib import Path
import runpy
import tempfile
from zipfile import ZipFile

root = Path(__file__).parent
writer_path = root.parent / "BKL046-MARS-runner-v487" / "transazione.py"
assert sha256(writer_path.read_bytes()).hexdigest() == "427680c7666c91b14fedfc69e4dd6028e9d0d371406ca07aeea5c64e133aaded"
writer = runpy.run_path(str(writer_path))
verify = runpy.run_path(str(root / "verifica_ricevuta.py"))["verify"]
encode = writer["encode"]
archive = root.parent / "BKL046-MARS-ripresa-portatile-v478" / "archivi" / "BKL046-MARS-PJSR-SCM-pacchetto-osservato-v465.zip"
with ZipFile(archive) as source:
    legacy_bytes = source.read("payload/lega.py")
assert sha256(legacy_bytes).hexdigest() == "c885ef5a73affff047a0abe2741df7012497c70c8c28e36ee3642ca01a5990f8"
legacy = {}
exec(compile(legacy_bytes, "pinned-lega.py", "exec"), legacy)
active, manifest, service = (legacy[key] for key in ("ACTIVE", "PROBE", "SERVICE"))
earliest = "2026-12-02T06:50:46.3855157Z"
floor = legacy["filetime"](earliest)
intent = encode({"schema": "BKL046_PJSR_PROBE_START_INTENT_V1", "host": "DSG-SHARED",
                 "service": service, "startedNotBeforeUtc": earliest, "activeSha256": active,
                 "commissioningManifestSha256": manifest})
candidate = {
    "schema": "BKL046_MARS_RECOVERY_DESIGN_V1", "attempt": "d7597be6-63a1-44ed-a20d-2b387bdc1b31",
    "reservation": "4cbfc473-7bd6-4314-a58c-92728127a9e8", "host": "DSG-SHARED",
    "observedBootId": 24, "priorStartExclusionProven": False, "dispatchAuthorized": False,
    "pixInsightAuthorized": False, "activeAndAcquiredSha256": active, "originalSha256": "b" * 64,
    "historicalIntentSha256": sha256(intent).hexdigest(),
}
report = {
    "schema": "BKL046_MARS_PJSR_SERVICE_COMMISSIONING_V1",
    "r4ReadOnly": {"activeSha256": active}, "allR4WritesDenied": True,
    "canonicallyAdmitted": False, "pixInsightStarted": False,
}
report_raw = (json.dumps(report, sort_keys=True) + "\n").encode()

def observe(start):
    start()
    return {"readyFiletime": floor + 1, "dispatchFiletime": floor + 2, "observedStopFiletime": floor + 6,
            "observation": {"service": service, "state": "Stopped", "exitCode": 0, "serviceExit": 0,
                            "process": {"pid": 7, "session": 0, "bootId": 24,
                                        "sequence": "10", "createdFiletime": str(floor + 3)}}}

def bind(when, observation, boot, stop):
    assert when == earliest
    readback = {"mode": "After", "filesVerified": 800, "canonicalUnchanged": True,
                "resultSha256": sha256(report_raw).hexdigest(), "serviceStopped": True, "started": False}
    return legacy["validate"](intent, report_raw, readback, observation, boot_id=boot, observed_stop=stop,
                              report_times=(floor + 4, floor + 5))


with tempfile.TemporaryDirectory() as directory:
    path = Path(directory)
    def publish(target, data):
        with target.open("xb") as file:
            file.write(data)
        return sha256(target.read_bytes()).hexdigest()
    pin = writer["run"](path, candidate, prerequisites=lambda: (intent, earliest, floor),
                        guard_before_marker=lambda: None, guard_before_start=lambda: None,
                        guard_before_terminal=lambda: None, observe=observe, dispatch=lambda: None,
                        bind_result=bind, publish=publish, read=Path.read_bytes)
    marker = (path / writer["DISPATCH"]).read_bytes()
    terminal = (path / writer["TERMINAL"]).read_bytes()

def check(design, mark, end, result, pin):
    return verify(design, mark, end, result, terminal_sha256=pin, service=service, manifest_sha256=manifest)

assert check(encode(candidate), marker, terminal, report_raw, pin)["observedPid"] == 7
wrong_pid = json.loads(terminal)
wrong_pid["observedProcess"]["pid"] = 8
wrong_pid = encode(wrong_pid)
bad_marker = json.loads(marker)
bad_marker["attempt"] = "94d42bf8-eccb-42fd-9ca4-454faef3c098"
variants = {
    "terminalHash": (marker, terminal, report_raw, "0" * 64, "RECOVERY_READ_PINS"),
    "markerSubstitution": (encode(bad_marker), terminal, report_raw, pin, "RECOVERY_READ_MARKER"),
    "reportedPid": (marker, wrong_pid, report_raw, sha256(wrong_pid).hexdigest(), "RECOVERY_READ_PROCESS"),
    "reportBytes": (marker, terminal, report_raw + b" ", pin, "RECOVERY_READ_BINDER"),
    "duplicateMarkerKey": (b'{"bootId":24,' + marker[1:], terminal, report_raw, pin, "RECOVERY_READ_ENCODING"),
}
def changed(raw, key, value):
    row = json.loads(raw)
    row[key] = value
    return encode(row)

for key, value in (("priorStartExclusionProven", 0), ("bootId", 24.0)):
    variants["terminalType." + key] = (
        marker, changed(terminal, key, value), report_raw, None, "RECOVERY_READ_TERMINAL")
    variants["markerType." + key] = (
        changed(marker, key, value), terminal, report_raw, pin, "RECOVERY_READ_MARKER")
variants["terminalUnknownField"] = (
    marker, changed(terminal, "unknown", True), report_raw, None, "RECOVERY_READ_TERMINAL")
numeric_process = dict(json.loads(terminal)["observedProcess"], pid=7.0)
variants["terminalProcessType"] = (
    marker, changed(terminal, "observedProcess", numeric_process), report_raw, None, "RECOVERY_READ_PROCESS")
for name, (mark, end, report_fixture, terminal_pin, expected) in variants.items():
    try:
        check(encode(candidate), mark, end, report_fixture, terminal_pin or sha256(end).hexdigest())
    except ValueError as exc:
        assert str(exc) == expected, (name, exc)
    else:
        raise AssertionError(name)
print(json.dumps({"writerReaderRoundTrip": True, "negativeCasesRejected": list(variants),
                  "pinnedLegacyValidatorInvoked": True, "liveReadbackPerformed": False, "serviceStarted": False, "pixInsightStarted": False}))