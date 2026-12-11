from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

root=Path(__file__).resolve().parent
spec=json.loads((root/"protocollo.json").read_bytes())
for leaf,pin in spec["pins"].items():
    assert sha256((root/leaf).read_bytes()).hexdigest()==pin
module={}
source=root/"sessione.py"
exec(compile(source.read_bytes(),str(source),"exec"),module)
out=Path(sys.argv[1]); out.mkdir()
subprocess.run([sys.argv[2],str(root/"fixture.cjs"),str(out)],check=True)
ready=out/"terminal-ready.json"
marker=ready.read_bytes()
expected=json.loads(marker)
pin=sha256((out/"terminal.json").read_bytes()).hexdigest()
assert pin==expected["receiptSha256"]

def read(file,limit):
    raw=file.read_bytes()
    assert len(raw)<=limit
    return raw,len(raw)

# With a terminal file already present, service a final PJSR request before
# considering the ready record consumable.
ready.rename(out/"pending-ready.json")
served=[]
def advance():
    served.append(True)
    if len(served)==2:
        (out/"pending-ready.json").rename(ready)

live=SimpleNamespace(poll=lambda:None)
wait=module["wait_until_terminal"]
assert wait(out,live,SimpleNamespace(serve_next=advance),expected,read)==pin
assert len(served)==2
for name,process,identity,ticks,why in (
    ("foreign-marker",live,dict(expected,reservation="foreign"),[0,0.01],"terminal readiness does not bind receipt"),
    ("process-exited",SimpleNamespace(poll=lambda:0),expected,[0,0.01],"original process exited before terminal evidence"),
    ("timeout",live,expected,[0,3],"native terminal evidence timed out"),
):
    clock=iter(ticks)
    try:
        wait(out,process,SimpleNamespace(serve_next=lambda:None),identity,read,duration=1,
             monotonic=lambda:next(clock),pause=lambda _:None)
    except ValueError as error:
        assert str(error)==why
    else:
        raise AssertionError(name)

report=dict(schema="BKL046_DRIZZLE_NATIVE_SESSION_TERMINAL_ORDER_TEST_V1",
    scenarios=["wait-for-flush","foreign-marker","process-exited","timeout"],
    pjsrSimulated=True,authorityOpened=False,nativeExecutions=0,scientificClosures=0,admissionRequested=False)
(out/"riepilogo.json").write_bytes((json.dumps(report,sort_keys=True)+"\n").encode())
print(json.dumps(report,sort_keys=True))
