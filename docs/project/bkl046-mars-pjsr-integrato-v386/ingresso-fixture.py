"""Real inherited-channel parent for an isolated R4 test. Products are synthetic."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

home=Path(__file__).parent.parent/"BKL046-MARS-roundtrip-operatore-node-v1"
raw=(home/"canale.py").read_bytes()
assert sha256(raw).hexdigest()=="c7fa55db4aa29e671c26b981ecaebe38cea8371361a068e297ad2dc9da91af60"
wire={}
exec(compile(raw,str(home/"canale.py"),"exec"),wire)
def encoded(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")
def digest(raw):
    return sha256(raw).hexdigest()
bind=json.loads(sys.stdin.buffer.readline(),object_pairs_hook=wire["unique"])
grant=bind["grant"]
reservation=grant["reservation"]
channel=wire["ParentAuthority"](
    sys.stdin.buffer,sys.stdout.buffer,operator_pid=bind["operator"]["pid"],
    reservation=reservation,operator_guard=lambda:True)

scope={k:bind["parent_scope"][k] for k in ("operation","reservation","session")}
scope.update(request=bind["request"],nonce=bind["nonce"],
             descriptorSha256="bbc407edd5284d4b74b8ed7347ff87e9f0876b585218f4cfce19a7fba65b0a84")
folder=Path(sys.argv[1])/reservation
folder.mkdir()
def keep(name,raw):
    with (folder/name).open("xb") as file:
        file.write(raw)
        file.flush()
        os.fsync(file.fileno())
    return digest(raw)
image=r"C:\Program Files\PixInsight\bin\PixInsight.exe"
source=keep("witness.js",b"isolated test data")
start=dict(action="START_NATIVE",**scope,profileSha256=bind["profile_sha256"],activeSha256=grant["activeSha256"],originalSha256=grant["originalSha256"],
           sourceSha256=source,argv=[image,"-n","--automation-mode","--no-startup-scripts","--no-startup-check-updates",
           "-r=O:\\BKL046-MARS-PJSR-ingresso-nativo-v354\\runs\\"+reservation+"\\witness.js"])
assert channel.exchange("START_NATIVE",start,timeout=5)["request"]==start
start_pin=keep("start-intent.json",encoded(start))

frame="b"*64
window=dict(pid=45326,creationFiletime="12345678901234567",session=scope["session"],exe=image,
            title="PixInsight",hwnd=153356,windowClass="Test class",threadId=122)
marker=" ".join(("DSG_BKL046_PJSR_TERMINAL_V2",scope["operation"],reservation,scope["request"],
                 scope["nonce"],frame,"OPEN_IMAGES=0"))
terminal=dict(schema="BKL046_MARS_PJSR_TERMINAL_EVIDENCE_V2",reservation=reservation,
              request=scope["request"],frameSha256=frame,marker=marker,transcriptSha256="d"*64,
              imageWindowCount=0,window={key:window[key] for key in ("pid","hwnd","session","creationFiletime","windowClass")})
terminal_pin=keep("terminal-evidence.json",encoded(terminal))
close=dict(action="CLOSE_NATURAL",**scope,terminalEvidenceSha256=terminal_pin,frameSha256=frame,window=window,startIntentSha256=start_pin,
           originalSha256=grant["originalSha256"])
assert channel.exchange("CLOSE_NATURAL",close,timeout=5)["request"]==close
close_pin=keep("close-intent.json",encoded(dict(schema="BKL046_PJSR_CLOSE_INTENT_V2",operation=scope["operation"],
        reservation=reservation,request=scope["request"],session=scope["session"],activeSha256=grant["activeSha256"],
        originalSha256=grant["originalSha256"],frameSha256=frame,terminalEvidenceSha256=terminal_pin,window=window))+b"\n")
body=dict(scope=scope,exit=dict(pid=window["pid"],creationFiletime=window["creationFiletime"],exitCode=0,windowGone=True),
          frameSha256=frame,terminalEvidenceSha256=terminal_pin,sourceSha256=source,startIntentSha256=start_pin,closeIntentSha256=close_pin)
body["nativeExitSha256"]=keep("native-exit.json",encoded(body))
assert channel.exchange("OUTCOME",body,timeout=5) is True
if sys.argv[2]=="modifiedAfterChannel":
    with (folder/"native-exit.json").open("ab") as file:
        file.write(b" ")

if sys.argv[2]=="modifiedTerminal":
    with (folder/"terminal-evidence.json").open("ab") as file:
        file.write(b" ")
