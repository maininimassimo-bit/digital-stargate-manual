import ast
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import sys
from threading import Lock


def load(path, name, env):
    module = ast.parse(path.read_bytes())
    node = next(it for it in module.body if isinstance(it, ast.FunctionDef) and it.name == name)
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), "exec"), env)
    return env[name]


def require(value, reason):
    if not value:
        raise ValueError(reason)


def wire(payload):
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()


root = Path(sys.argv[1])
actions = ("START_ORIENTATION_PROBE", "CLOSE_ORIENTATION_PROBE", "RELEASE_ORIENTATION_PROBE")
scope = {"fixture": True}
claim = {"claimSha256": "a" * 64, "sessionNonce": "fixture"}
time = [1000]
events = []


def utc_ms():
    return time[0]


def envelope(action, expires=9000):
    return wire(dict(schema="ZTF_ORIENTATION_ACTION_PERMIT_V1", request={"action": action},
                     **claim, notBeforeMs=1000, expiresAtMs=expires))


def signer(raw):
    assert json.loads(raw)["observedAtMs"] == time[0]
    return b"x" * 64


binder = load(root/"osserva_permesso.py", "bind_probe_observer", dict(
    require=require, wire=wire, from_pairs=dict, json=json, utc_ms=utc_ms, sha256=sha256,
    ACTIONS=actions, b64encode=b64encode, Lock=Lock))
observe = binder(scope=scope, claim=claim, read_live=lambda: scope,
                 read_start=lambda: {"action":actions[0]}, read_close=lambda: {"action":actions[1]},
                 read_release=lambda: {"action":actions[2]}, sign=signer)
packets = {act:observe(envelope(act)) for act in actions}
assert [json.loads(packets[act])["body"]["expiresAtMs"] for act in actions] == [6000, 2500, 6000]


class Stop:
    def __init__(self, interrupted):
        self.interrupted = interrupted
        self.calls = []
    def wait(self, seconds):
        self.calls.append(seconds)
        if not self.interrupted:
            time[0] += round(seconds * 1000)
        return self.interrupted


def trace(*row):
    events.append(row)


wrap = load(root/"emittente_fixture_scm.py", "expire_close_observation",
            dict(require=require,json=json,utc_ms=utc_ms))
def already_signed(raw):
    return packets[json.loads(raw)["request"]["action"]]

stop = Stop(False)
delayed = wrap(already_signed, stop, trace)
assert delayed(envelope(actions[0])) is packets[actions[0]] and not stop.calls
assert delayed(envelope(actions[1])) is packets[actions[1]] and stop.calls == [1.54]
assert time[0] == 2540
assert delayed(envelope(actions[2])) is packets[actions[2]] and stop.calls == [1.54]
assert events == [(1,0,"fixture_expiry_delay_begin"),(1,0,"fixture_expiry_delay_end")]

try:
    wrap(already_signed, Stop(True), trace)(envelope(actions[1]))
except ValueError as error:
    assert str(error) == "ZTF_COMBINED_FIXTURE_STOPPED"
else:
    raise AssertionError("Stop has not prevented delivery")

print(json.dumps(dict(caseCount=5, closeTtlMs=1500, otherTtlMs=5000, delayToExpiryPlusMs=40,
                      samePacketDelivered=True, actualSigningServiceStarted=False)))