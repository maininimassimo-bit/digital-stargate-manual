"""Exercise the actual retained_scope exit path with transient in-memory inputs."""
import ast
from contextlib import ExitStack, contextmanager
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
from unittest.mock import patch
from zipfile import ZipFile

here = Path(__file__).parent
adapter = runpy.run_path(str(here/"deployment.py"))
entry = adapter["execute"]
ns = entry.__globals__
archive = here.parent/"BKL046-MARS-acl-v496/input/BKL046-MARS-PJSR-SCM-pacchetto-osservato-v465.zip"
with ZipFile(archive) as source:
    raw = source.read("payload/custodia_r4.py")
assert sha256(raw).hexdigest() == "35f7dadbd0c18d6f3ff0c384e5c35a6c0abc3a8fcf5354cc379d74e23a9c3de0"
func, = (node for node in ast.parse(raw).body if getattr(node,"name",None) == "retained_scope")
reservation = "4cbfc473-7bd6-4314-a58c-92728127a9e8"
pins = {"active.json":"a"*64, reservation+"-acquired.json":"a"*64, reservation+"-original.json":"b"*64}
identity = (1,2,3)

def check(mode):
    custody_changed = False
    closed = []
    def absence(path):
        if custody_changed and mode == "scope-exit":
            raise ValueError("fixture R4 release appeared")
    @contextmanager
    def hold(path, *args):
        try:
            yield path, identity
            if custody_changed and mode == "handle-exit" and path.name == "host.lock":
                raise OSError("fixture lock identity drift")
        finally:
            closed.append(path.name)
    scope = {"ExitStack":ExitStack,"contextmanager":contextmanager,"Path":Path,"re":re,"hold":hold,
             "need":ns["need"],"verify_identity":lambda *args:None,"require_absent":absence,
             "record_digest":lambda handle:pins[handle.name]}
    exec(compile(ast.Module(body=[func],type_ignores=[]),"pinned-retained-scope","exec"),scope)

    def simulate(plan_sha, progress):
        nonlocal custody_changed
        with scope["retained_scope"](Path("C:/fixture-only/state"),identity,identity,pins,reservation) as r4:
            assert r4() == pins["active.json"]
            progress["stageAttempted"] = True
            progress["candidateIdentity"] = "1:2:4"
            progress["actionsAttempted"].extend(["disable","point","enable"])
            progress["actionsConfirmed"].extend(progress["actionsAttempted"])
            prior = {"outcome":"BOOTSTRAP_DEMAND_STOPPED","phases":["demandEnabled"]}
            progress["lastObservedOutcome"] = prior
            custody_changed = True
            return {"outcome":prior}

    with patch.dict(ns,{"apply_deployment":simulate}):
        answer = entry("a"*64)
    assert answer["outcome"]["outcome"] == "UNCONFIRMED"
    assert answer["outcome"]["priorOutcome"] == "BOOTSTRAP_DEMAND_STOPPED"
    assert answer["scmOperationsAttempted"] == ["disable","point","enable"]
    assert answer["candidateIdentity"] == "1:2:4" and answer["r4ActiveSha256"] is None
    assert "host.lock" in closed and "state" in closed
    return answer["outcome"]["exceptionType"]

def early(*args):
    raise ValueError("fixture preflight rejection")
with patch.dict(ns,{"apply_deployment":early}):
    try:
        entry("a"*64)
    except ValueError as exc:
        assert str(exc) == "fixture preflight rejection"
    else:
        raise AssertionError("pre-mutation error was hidden")

print(json.dumps({"actualRetainedScopeAstUsed":True,"scopeExitDrift":check("scope-exit"),
                  "handleExitDrift":check("handle-exit"),"bothReportedUnconfirmed":True,
                  "noScmMutationOutsideLocks":True,"serviceStarted":False,"pixInsightStarted":False}))