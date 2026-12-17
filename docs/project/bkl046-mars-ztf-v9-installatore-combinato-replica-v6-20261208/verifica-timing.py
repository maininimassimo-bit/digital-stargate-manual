import ast
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import re
import sys
import threading
from types import SimpleNamespace
from base64 import b64encode

module = ast.parse(Path(sys.argv[1]).read_bytes())
binding = next(node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == "bind_vault")
def require(value, reason):
    if not value:
        raise ValueError(reason)
def wire(payload):
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
@contextmanager
def open_record(path):
    yield path
def bind_mock(*, read_authorized, **_):
    def protect(raw):
        assert read_authorized() == raw
        assert read_authorized() == raw
        return b"fixture signature"
    return protect
scope = {"operation": "fixture", "reservation": "replica", "session": 2}
claim = {"action": "ACQUIRE", "claimSha256": "a" * 64, "sessionNonce": "fixture"}
actions = ("START_ORIENTATION_PROBE", "CLOSE_ORIENTATION_PROBE", "RELEASE_ORIENTATION_PROBE")
raw = wire(dict(schema="ZTF_ORIENTATION_ACTION_PERMIT_V1",
                request=dict(scope, claimSha256=claim["claimSha256"], action=actions[0]),
                claimSha256=claim["claimSha256"], sessionNonce="fixture", grantSha256="b" * 64,
                notBeforeMs=100, expiresAtMs=10100))
ok = dict(verified=True)
late = dict(verified=False, reason="ZTF_PROBE_OBSERVER_TIME")
results = []
for answers, failure in (([ok, ok], None), ([late], 1), ([ok, late], 2)):
    iterator = iter(answers)
    def run(*args, **kwargs):
        answer = next(iterator)
        return SimpleNamespace(returncode=0 if answer["verified"] else 2, stdout=wire(answer), stderr=b"")
    env = dict(require=require, OPERATION="fixture", ACTIONS=actions, PIN=re.compile("[a-f0-9]{64}"),
               Lock=threading.Lock, utc_ms=lambda: 120, json=json, from_pairs=dict, wire=wire, b64encode=b64encode,
               sha256=hashlib.sha256, identity=lambda path: path, open_record=open_record, NODE="node", VERIFIER="verifier",
               file_digest=lambda path, algorithm: SimpleNamespace(hexdigest=lambda: path),
               NODE_PIN="node", VERIFIER_PIN="verifier",
               subprocess=SimpleNamespace(run=run, CREATE_NO_WINDOW=0), _bind_vault=bind_mock)
    exec(compile(ast.Module(body=[binding], type_ignores=[]), "<bind-vault>", "exec"), env)
    rows=[]
    issue=env["bind_vault"](scope=scope, claim=claim, grant_sha256="b"*64, read_live=lambda: scope,
                             request_observation=lambda raw: b"mock observer packet", observer_public="test",
                             observer_sha256="c"*64, read_sealed=lambda: b"not opened", blob_sha256="d"*64,
                             operator_public="test2", verify_token=lambda: None,
                             trace=lambda *row: rows.append(row))
    if failure is None:
        assert issue(raw) == b"fixture signature"
        assert rows[-1] == (0, 2, "issue_pass")
    else:
        try:
            issue(raw)
        except ValueError as error:
            assert str(error) == "ZTF_PROBE_OBSERVER_TIME"
        else:
            raise AssertionError("Expected refusal")
        assert rows[-1] == (0, failure, "node_time_refused")
        try:
            issue(raw)
        except ValueError as error:
            assert str(error) == "ZTF_PROBE_VAULT_FENCED"
        else:
            raise AssertionError("Expected fence")
    results.append(dict(refusedCheck=failure, events=len(rows), finalEvent=rows[-1][-1]))
print(json.dumps(dict(cases=results, realVaultRead=False, nativeAdmission=False)))