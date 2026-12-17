import ast
import json
from pathlib import Path
import sys

module = ast.parse(Path(sys.argv[1]).read_bytes())
helper = next(node for node in module.body if isinstance(node, ast.FunctionDef)
              and node.name == "expire_close_observation")
def require(value, reason):
    if not value:
        raise ValueError(reason)
env = dict(json=json, require=require)
exec(compile(ast.Module(body=[helper], type_ignores=[]), "<expiry fixture>", "exec"), env)
wrap = env["expire_close_observation"]
packet = object()
class Stop:
    def __init__(self, interrupted):
        self.interrupted = interrupted
        self.calls = []
    def wait(self, seconds):
        self.calls.append(seconds)
        return self.interrupted
def payload(action):
    return json.dumps({"request": {"action": action}}).encode()
events = []
stop = Stop(False)
def observe(raw):
    events.append(("observer", json.loads(raw)["request"]["action"]))
    return packet
def trace(*row):
    events.append(row)
delayed = wrap(observe, stop, trace)
assert delayed(payload("START_ORIENTATION_PROBE")) is packet and not stop.calls
assert delayed(payload("CLOSE_ORIENTATION_PROBE")) is packet and stop.calls == [5.2]
assert delayed(payload("RELEASE_ORIENTATION_PROBE")) is packet and stop.calls == [5.2]
assert events[1:4] == [("observer","CLOSE_ORIENTATION_PROBE"),
                       (1,0,"fixture_expiry_delay_begin"),(1,0,"fixture_expiry_delay_end")]
stop = Stop(True)
try:
    wrap(observe, stop, trace)(payload("CLOSE_ORIENTATION_PROBE"))
except ValueError as error:
    assert str(error) == "ZTF_COMBINED_FIXTURE_STOPPED"
else:
    raise AssertionError("Stop has not prevented delivery")
assert events[-1] == (1,0,"fixture_expiry_delay_begin")
print(json.dumps(dict(cases=4, unchangedSignedPacket=True, waitSeconds=5.2, actualServiceStarted=False)))