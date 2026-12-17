from hashlib import sha256
import json
from pathlib import Path
import sys
from time import monotonic
from uuid import uuid4

import terminale as t

active=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
before=active.read_bytes()
scope=dict(operation=t.OPERATION,reservation=str(uuid4()),request=uuid4().hex,nonce=uuid4().hex)
window=dict(pid=234,hwnd=9001,session=2,creationFiletime="12344",windowClass="TestClass")
pin="c"*64
marker=t.expected_marker(scope,pin)
base=dict(**window,consoleDocumentId="2,42",transcript="loading...\r\n"+marker+"\r\n",
          windowInteractionState="ReadyForUserInteraction",consoleIdle=True,
          ownedModalWindows=0,otherVisibleWindows=0,visibleDataDocuments=0)
def run(rows,override=None):
    rows=iter(rows)
    def capture(target):
        assert target==window
        return {**next(rows),"inspectionTime":monotonic()} if override is None else override
    return t.read_terminal(scope,pin,window,revalidate=lambda:dict(window),observe=capture)

summary=run([base,base])
assert summary["marker"]==marker and summary["imageWindowCount"]==0 and summary["window"]==window
def rejected(thunk,error):
    try:
        thunk()
    except ValueError as exc:
        assert str(exc)==error,exc
    else:
        raise AssertionError(error)
scenarios=[
    ("wrongWindow",{"pid":312},"PJSR_TERMINAL_WINDOW_IDENTITY"),
    ("busyWindow",{"windowInteractionState":"Running"},"PJSR_TERMINAL_BUSY_OR_DOCUMENT"),
    ("activeConsole",{"consoleIdle":False},"PJSR_TERMINAL_BUSY_OR_DOCUMENT"),
    ("modalDialog",{"ownedModalWindows":1},"PJSR_TERMINAL_BUSY_OR_DOCUMENT"),
    ("extraWindow",{"otherVisibleWindows":1},"PJSR_TERMINAL_BUSY_OR_DOCUMENT"),
    ("openDocument",{"visibleDataDocuments":1},"PJSR_TERMINAL_BUSY_OR_DOCUMENT"),
    ("wrongMarker",{"transcript":marker.replace(scope["nonce"],"a"*32)},"PJSR_TERMINAL_MARKER_BINDING"),
    ("duplicateMarker",{"transcript":marker+"\n"+marker},"PJSR_TERMINAL_MARKER_BINDING"),
    ("trailingError",{"transcript":marker+"\n*** Error during cleanup"},"PJSR_TERMINAL_TRAILING_OUTPUT"),
]
for _,override,error in scenarios:
    rejected(lambda:run([base,{**base,**override}]),error)
rejected(lambda:run([],override={**base,"inspectionTime":monotonic()-3}),"PJSR_TERMINAL_OBSERVATION_STALE")
rejected(lambda:run([base,{**base,"consoleDocumentId":"9,9"}]),"PJSR_TERMINAL_OBSERVATION_DRIFT")
assert active.read_bytes()==before

summary=dict(schema="BKL046_MARS_PJSR_TERMINAL_OBSERVER_FIXTURE_V1",acceptedFreshPairedObservation=True,
             rejected=[case[0] for case in scenarios]+["staleObservation","differentConsoleDocument"],
             observerSimulated=True,canonicalUnchanged=True,pixInsightStarted=False)
raw=(json.dumps(summary,sort_keys=True,indent=2)+"\n").encode()
with Path(sys.argv[1]).open("xb") as file:
    file.write(raw)
print(sha256(raw).hexdigest())
