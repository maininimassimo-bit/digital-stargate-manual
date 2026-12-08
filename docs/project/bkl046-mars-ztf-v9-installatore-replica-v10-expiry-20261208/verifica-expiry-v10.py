import ast
import json
from pathlib import Path
import sys

module = ast.parse(Path(sys.argv[1]).read_bytes())
helper = next(node for node in module.body if isinstance(node, ast.FunctionDef)
              and node.name == "expire_before_second_close_check")
def require(value, reason):
    if not value:
        raise ValueError(reason)
env = dict(require=require)
exec(compile(ast.Module(body=[helper], type_ignores=[]), "<expiry fixture>", "exec"), env)
wrap = env["expire_before_second_close_check"]
events = []
class Stop:
    def __init__(self, interrupted):
        self.interrupted = interrupted
        self.calls = []
    def wait(self, seconds):
        self.calls.append(seconds)
        return self.interrupted

stop=Stop(False)
trace=wrap(lambda *row:events.append(row), stop)
for row in ((0,1,"verify_enter"), (0,2,"verify_enter"), (1,1,"verify_enter"),
            (1,1,"node_pass"), (1,2,"verify_enter"), (2,1,"verify_enter"), (2,2,"verify_enter")):
    trace(*row)
assert stop.calls == [1.54]
assert events[4:7] == [(1,2,"verify_enter"),(1,2,"fixture_expiry_delay_begin"),(1,2,"fixture_expiry_delay_end")]

try:
    wrap(lambda *row:events.append(row), Stop(True))(1,2,"verify_enter")
except ValueError as error:
    assert str(error) == "ZTF_COMBINED_FIXTURE_STOPPED"
else:
    raise AssertionError("Stop has not prevented delivery")
assert events[-1] == (1,2,"fixture_expiry_delay_begin")
print(json.dumps(dict(traceCases=8, phase=1, check=2, waitSeconds=1.54, realServiceStarted=False)))