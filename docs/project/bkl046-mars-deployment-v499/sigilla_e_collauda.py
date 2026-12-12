from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

root = Path(sys.argv[1])
adapter = runpy.run_path(str(root / "deployment.py"))
pre = adapter["PREFLIGHT"]
baseline = json.loads(adapter["checked"](pre / "riscontro.json", adapter["PRE_REPORT"]))
row = {
    "schema":"BKL046_MARS_BOOTSTRAP_DEPLOYMENT_PLAN_V1", "host":"DSG-SHARED", "bootId":24,
    "attempt":"bdb77fdc16f34fe98136f290772768da", "preflightSha256":adapter["PRE_REPORT"],
    "probeTerminalSha256":baseline["probeReceiptSha256"], "r4ActiveSha256":baseline["r4ActiveSha256"],
    "manifestSha256":baseline["bootstrapManifestSha256"], "configurationSha256":baseline["bootstrapConfigurationSha256"],
    "adapterSha256":sha256((root/"deployment.py").read_bytes()).hexdigest(),
    "nativeAdmission":False, "pixInsight":False, "startService":False,
}
raw = adapter["encode"](row)
pin = sha256(raw).hexdigest()
with (root/"piano.json").open("xb") as file:
    file.write(raw)
modules = adapter["dependencies"]()
assert set(modules) == {"transition","scm","tree","compose"}
assert modules["scm"]["inspect"]()["state"] == 1
call = adapter["execute"]
ns = call.__globals__
def refuse(fn, why):
    try:
        fn()
    except ValueError as exc:
        assert str(exc) == why
    else:
        raise AssertionError(why)
refuse(lambda: call("0"*64), "DEPLOY_V499_SOURCE")
bad = adapter["encode"]({**row, "startService": 0})
read = ns["checked"]
with patch.dict(ns, {"checked": lambda path, expected: bad if path.name == "piano.json" else read(path, expected)}):
    refuse(lambda: call(sha256(bad).hexdigest()), "DEPLOY_V499_PLAN_SCOPE")
with patch.object(sys, "executable", str(root/"deploy-fixture-python.exe")), \
     patch.object(Path, "resolve", lambda path, strict=True: path):
    refuse(lambda: call(pin), "DEPLOY_V499_EXTERNAL_RUNTIME")
print(json.dumps({"planSha256":pin,"adapterSha256":row["adapterSha256"],"modulesPinned":4,
                  "nonBooleanStartRejected":True,"externalRuntimeRequired":True,
                  "mutatedPlanRejected":True,"serviceStarted":False,"pixInsightStarted":False}))