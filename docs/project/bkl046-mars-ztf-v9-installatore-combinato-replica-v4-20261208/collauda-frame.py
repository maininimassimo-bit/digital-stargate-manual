"""Exercise the actual reviewed pipe reader at the integrated runner frame size."""
from io import BytesIO
from pathlib import Path
import ast
import json
import sys

stage, runner, fixture = map(Path, sys.argv[1:])
sys.path.insert(0,str(stage))
from rilascio import read_reply
from conferma import wire
tree=ast.parse(runner.read_text())
calls=[node for node in ast.walk(tree) if isinstance(node,ast.Call) and
       isinstance(node.func,ast.Name) and node.func.id=="read_reply"]
limits=[keyword.value.value for call in calls for keyword in call.keywords if keyword.arg=="maximum"]
assert limits==[32768,32768,2048]
data=json.loads(fixture.read_bytes())
record={"fixture":data,"testOnly":True}
payload=wire(record)
assert read_reply(BytesIO(payload+b"\n"),2,maximum=limits[0])==record
try:
    read_reply(BytesIO(payload+b"\n"),2,maximum=65536)
except ValueError as error:
    assert str(error)=="ZTF_RELEASE_REPLY_LIMIT"
else:
    raise AssertionError("Unexpected reader limit")
functions = [node for node in tree.body if isinstance(node, ast.FunctionDef) and
             node.name in ("send", "require")]
namespace = {"wire": wire}
exec(compile(ast.Module(body=functions, type_ignores=[]), str(runner), "exec"), namespace)
def exact_size_record(size):
    record = {"padding": ""}
    record["padding"] = "x" * (size - len(wire(record)) - 1)
    assert len(wire(record) + b"\n") == size
    return record
boundary = exact_size_record(32768)
stream = BytesIO()
namespace["send"](stream, boundary)
assert len(stream.getvalue()) == 32768
stream.seek(0)
assert read_reply(stream, 2, maximum=32768) == boundary
stream = BytesIO()
try:
    namespace["send"](stream, exact_size_record(32769))
except ValueError as error:
    assert str(error) == "ZTF_QT_RUN_REPLICA_FRAME_SIZE"
    assert not stream.getvalue()
else:
    raise AssertionError("Oversized frame written")
print(json.dumps(dict(parentAndObserverLimits=limits, fixtureFrameBytes=len(payload)+1,
    boundaryFrameAccepted=32768, oversizedFrameRejected=32769,
    exactReaderAccepted=True, previousLimitRejected=True, scmStarted=False, guiStarted=False)))
