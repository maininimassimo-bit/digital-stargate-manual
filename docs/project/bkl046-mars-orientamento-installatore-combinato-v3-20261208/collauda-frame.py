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
print(json.dumps(dict(parentAndObserverLimits=limits, fixtureFrameBytes=len(payload),
    exactReaderAccepted=True, previousLimitRejected=True, scmStarted=False, guiStarted=False)))
