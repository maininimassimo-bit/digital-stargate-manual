from pathlib import Path
import json
import runpy
import os
from tempfile import TemporaryDirectory
from unittest.mock import patch

root = Path(__file__).parent
ns = runpy.run_path(str(root / "deployment.py"))
transition = ns["dependencies"]()["transition"]
plan = transition["Plan"]("a"*64, "b"*64, "c"*64, "d"*64, "e"*64, "f"*64, "1:2:3")
success = {"outcome":"BOOTSTRAP_DEMAND_STOPPED","phases":["demandEnabled"]}

class Model:
    def __init__(self, mode):
        self.mode = mode
        self.start = "Demand"
        self.disable_calls = 0

    def observe(self):
        if self.mode == "scope-invalid":
            raise ValueError("unverified R4 scope")
        return transition["Snapshot"](transition["SERVICE"], transition["SID"], "Stopped", self.start,
                                       plan.bootstrap_config, plan.bootstrap_manifest,
                                       plan.root_identity, plan.r4_active)
    def disable(self):
        self.disable_calls += 1
        self.start = "Disabled"

def fail(message):
    raise ValueError(message)

cases = {}
for mode in ("success", "retired-readback", "scope-invalid", "final-status", "prior-disabled"):
    backend = Model(mode)
    def scope():
        if mode == "scope-invalid":
            fail("unverified R4 scope")
    def retired():
        if mode == "retired-readback":
            fail("retired report changed")
        if mode == "final-status":
            backend.start = "Other"
        return plan.probe_receipt
    prior = {"outcome":"DISABLED","phases":[]} if mode == "prior-disabled" else success
    answer = ns["qualify_final"](prior, transition, backend, plan, scope, retired, ["disable","point","enable"])
    expected = {
        "success":("BOOTSTRAP_DEMAND_STOPPED",0), "retired-readback":("DISABLED",1),
        "scope-invalid":("UNCONFIRMED",0), "final-status":("DISABLED",1), "prior-disabled":("DISABLED",0),
    }[mode]
    assert (answer["outcome"], backend.disable_calls) == expected
    cases[mode] = answer["outcome"]
with TemporaryDirectory() as scratch:
    stage = Path(scratch)
    raw = b"fixture file"
    records = {"runtime.bin": (len(raw), ns["digest"](raw))}
    archive = type("Archive", (), {"read": lambda self, path:raw})()
    order = []
    def sync(fd):
        order.append("flush")
        real_sync(fd)
    real_sync = os.fsync
    with patch.object(os, "fsync", sync):
        ns["stage_payload"](stage,records, {""},archive,stage,{"OUTPUT":"bootstrap-output"},
                            lambda *args:order.append("acl"))
    assert order == ["flush","acl","acl"] and (stage/"runtime.bin").read_bytes() == raw
print(json.dumps({"stageSyncBeforeAcl":True,"postEnableCases":cases,"scmSimulated":True,"pixInsightStarted":False},sort_keys=True))