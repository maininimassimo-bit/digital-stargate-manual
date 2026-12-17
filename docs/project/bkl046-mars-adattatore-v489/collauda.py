from contextlib import contextmanager, nullcontext
from hashlib import sha256
import json
from pathlib import Path
import runpy
from types import SimpleNamespace
from unittest.mock import patch

here = Path(__file__).parent
adapter = runpy.run_path(str(here / "adattatore.py"))["run"]
ns = adapter.__globals__
real_load = ns["load"]
writer = real_load(here.parent / "BKL046-MARS-runner-v487/transazione.py",
                   "427680c7666c91b14fedfc69e4dd6028e9d0d371406ca07aeea5c64e133aaded")
intent = b"fixture historical intent"
historical = sha256(intent).hexdigest()
active, manifest = "a" * 64, "d" * 64
attempt = "d7597be6-63a1-44ed-a20d-2b387bdc1b31"
design = {"schema": "BKL046_MARS_RECOVERY_DESIGN_V1", "attempt": attempt, "observedBootId": 24,
          "host": "DSG-SHARED", "reservation": "4cbfc473-7bd6-4314-a58c-92728127a9e8",
          "activeAndAcquiredSha256": active, "originalSha256": "b" * 64, "historicalIntentSha256": historical,
          "inspectionSha256": ns["BEFORE_SHA"], "priorStartExclusionProven": False,
          "dispatchAuthorized": False, "pixInsightAuthorized": False}
design_pin = sha256(writer["encode"](design)).hexdigest()

def scenario(mode):
    records, orders = {}, []
    boot = 24
    locked = False
    r4_held = False
    root, control = ns["ROOT"], ns["CONTROL"]
    marker, terminal = root / "probe-dispatch.json", root / "probe-terminal.json"
    result = control / "probe-output/probe-result.json"
    result_raw = (json.dumps({"schema": "BKL046_MARS_PJSR_SERVICE_COMMISSIONING_V1",
                  "r4ReadOnly": {"activeSha256": active}, "allR4WritesDenied": True,
                  "canonicallyAdmitted": False, "pixInsightStarted": False}, sort_keys=True) + "\n").encode()
    process = {"pid": 7, "session": 0, "bootId": 24, "sequence": "10", "createdFiletime": "25"}
    def absent(path):
        if path in records:
            raise FileExistsError(path)
    def prereq(*args):
        for path in (marker, terminal, result):
            absent(path)
        return intent, "fixture", 20
    def bounded(path, limit):
        return records[path], (26, 27)
    def read_bound(*args, **kwargs):
        raw = writer["encode"]({"schema": "BKL046_PJSR_PROBE_TERMINAL_EVIDENCE_V1",
            "host": "DSG-SHARED", "service": ns["SERVICE"], "manifestSha256": manifest, "activeSha256": active,
            "attemptSha256": historical, "resultSha256": sha256(result_raw).hexdigest(),
            "observedProcess": process, "observedStopFiletime": "28",
            "reportBirthFiletime": "26", "reportWriteFiletime": "27"})
        return raw, sha256(raw).hexdigest()

    @contextmanager
    def lock(*args):
        nonlocal locked
        locked = True
        try:
            yield
        finally:
            locked = False
    @contextmanager
    def r4():
        nonlocal r4_held
        assert locked and not r4_held
        r4_held = True
        try:
            yield lambda: active
        finally:
            r4_held = False
    def hold(path, *args):
        ident = ns["CONTROL_ID"] if path == control else ns["INTENT_ID"]
        return nullcontext((path, ident))
    def publish(path, raw, create, read):
        assert locked and path not in records
        assert r4_held == (path == terminal)
        records[path] = raw
        orders.append(path.name)
        return sha256(read(path)).hexdigest()
    def guarded(watch, start, *, validate, bind_boundaries, filetime):
        validate()
        bind_boundaries(lambda: orders.append("observer-before-marker"),
                        lambda: orders.append("observer-before-start"))
        start()
        return {"readyFiletime": 21, "dispatchFiletime": 24, "observedStopFiletime": 28,
                "observation": {"process": process, "state": "Stopped", "exitCode": 0, "serviceExit": 0}}
    def simulated_scm(args, **kw):
        assert args == [str(ns["SC"]), "start", ns["SERVICE"]]
        assert locked and not r4_held and marker in records and terminal not in records
        orders.append("simulated-scm")
        records[result] = result_raw
    def clock():
        if mode == "boot-drift" and marker in records:
            return {"bootId": 25}
        return {"bootId": boot}
    libs = {
        "custodia_r4": {"hold":hold,"verify_identity":lambda *args:None,"record_digest":lambda _:historical,
                       "production_scope":r4},
        "acl_bootstrap": {"descriptor":lambda *_:None}, "r4_access": {"sid_text":None},
        "intento": {"lock_existing":lock,"acl_required":lambda *args:None},
        "lega": {"bounded_file":bounded,"read_and_bind":read_bound,"PROBE":manifest},
        "ricevuta_osservata": {"prerequisites":prereq,"publish_exclusive":publish,"absent":absent,
                               "DISPATCH":marker.name,"EVIDENCE":terminal.name,
                               "TARGET_RESULT":"probe-output/probe-result.json"},
        "ricevuta": {"current_process":clock}, "preosservazione":{"now_filetime":lambda:24},
        "osserva-servizio": {},
    }
    modules = {
        "contratto.py":{"record_candidate":lambda *args:design},
        "avvia_sonda.py":{"shell":SimpleNamespace(IsUserAnAdmin=lambda: True),
                          "component":lambda name, pin:libs[name],"PINS":{key:None for key in libs},
                          "create_admin_file":None},
        "portatile.py":{"portable_after":lambda stamp:None},
        "confine.py":{"run_guarded":guarded},
        "osservatore_scm.py":{"PINS":{"osserva-servizio.py":None},"protected_watch":None,
                              "debug_scope":nullcontext},
        "ispeziona.py":{"verified_scm":lambda:lambda *args:None,"read_before":lambda:800},
    }
    def load(path, pin, location=None):
        return modules[path.name] if path.name in modules else real_load(path, pin, location)
    with patch.dict(ns, {"load": load, "gethostname": lambda:"DSG-SHARED"}), \
         patch.object(ns["subprocess"], "run", simulated_scm):
        try:
            final = adapter(design_pin, attempt, b"", b"")
        except ValueError as exc:
            assert mode == "boot-drift" and str(exc) == "RECOVERY_ADAPTER_BOOT_INTENT"
            assert marker in records and result not in records and terminal not in records
            assert orders == ["observer-before-marker", marker.name]
        else:
            assert mode == "success" and final["observedPid"] == 7
            assert orders == ["observer-before-marker", marker.name, "observer-before-start",
                              "simulated-scm", terminal.name]

scenario("success")
scenario("boot-drift")
print(json.dumps({"adapterConnectedRealWriterReader": True, "bootDriftAfterMarkerSuppressesStart": True,
                  "transitionLockHeld": True, "r4LockReleasedForProbe": True,
                  "scmSimulated": True, "pixInsightStarted": False}, sort_keys=True))