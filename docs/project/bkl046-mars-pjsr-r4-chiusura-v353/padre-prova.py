"""Original R4 parent for isolated, explicitly non-PixInsight replay."""
from hashlib import sha256
import ctypes as ct
from ctypes import wintypes as w
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

here=Path(__file__).parent
root=here.parent
sys.path.insert(0,str(here))
from original_parent import _original_parent

def pinned(path,wanted):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=wanted:
        raise ValueError("PJSR_REPLAY_MODULE_PIN:"+path.name)
    return raw

v351=root/"BKL046-MARS-PJSR-testimone-v351"
src=v351/"prepara_avvio.py"
pinned(src,"07f3f6cfb6ba0060f1b048d86768de601f38823a7cccd14ec1108b688e36f7ec")
sys.path.insert(0,str(v351))
from prepara_avvio import fixed_plan,render,PLAN
from attesta_testimone import OriginalPeer
plan=fixed_plan()
v350=root/"BKL046-MARS-DECam-pipe-locale-v350"
pinned(v350/"pipe_locale.py",plan["localPipeSha256"])
sys.path.insert(0,str(v350))
from pipe_locale import LocalPipe
identity=root/"BKL046-MARS-roundtrip-padre-figlio-v1/identita.py"
api={"__name__":"test_helper"}
exec(compile(pinned(identity,"3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca"),
             str(identity),"exec"),api)
qt_source=here/"testimone-grafico.py"
window_module=root/"BKL046-MARS-roundtrip-padre-composto-v1/identifica.py"
window_api={"__name__":"witness_window"}
exec(compile(pinned(window_module,"39303c1aedf978cb644093ce36d1eb500f3cd4175d539be462e8baf65dd7f075"),str(window_module),"exec"),window_api)
post_close=ct.WinDLL("user32",use_last_error=True).PostMessageW
post_close.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM]
post_close.restype=w.BOOL
title="DSG R4 Witness "+uuid4().hex
runtime="C:/Program Files/DSG-MARS-UI-v11/qt-runtime"

def emit(**row):
    print(json.dumps(row),flush=True)

lease=json.loads(sys.stdin.buffer.readline())
registry=Path(lease["state"])
if registry.name!="r4-fixture-state" or registry.parent.parent!=here or not registry.parent.name.startswith("tmp-"):
    raise ValueError("PJSR_REPLAY_ISOLATED_STATE_REQUIRED")
parent_scope=lease["scope"]
scope={k:parent_scope[k] for k in ("operation","reservation","session")}
scope.update(request=uuid4().hex,nonce=uuid4().hex,descriptorSha256=PLAN)
grant=lease["grant"]
spawned=False
try:
    with _original_parent(registry,parent_scope,lease["ack"],grant,lease["guardianPid"]) as observe:
        emit(status="PARENT_BOUND")
        if sys.stdin.buffer.readline()!=b"prepare\n":
            raise ValueError("PJSR_REPLAY_PROTOCOL")
        prepared=render(scope,grant,verified_admission=lambda s,g:s==scope and g==grant and observe(parent_scope))
        with LocalPipe(prepared["endpoint"]) as listener:
            observe(parent_scope)
            child=subprocess.Popen([sys.executable,"-I","-S","-B","-u",str(qt_source),runtime,prepared["endpoint"],title],
                                   stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            spawned=True
            try:
                with api["LiveProcess"](child.pid) as hold:
                    image=hold.observe()
                    if image["session"]!=scope["session"]:
                        raise ValueError("PJSR_REPLAY_SESSION")
                    proof=OriginalPeer(hold,launch_facts=image,scope=scope,
                                       assert_admitted=lambda s:dict(s)==scope and observe(parent_scope))
                    child.stdin.write(prepared["frame"].hex().encode()+b"\n")
                    child.stdin.flush()
                    transport=listener.accept(3)
                    frame_pin=proof.authenticate(transport,field="Witness",invocation="pipe-witness-v351",
                                  reply_sha256=prepared["intentSha256"],seconds=1)
                    if frame_pin!=prepared["frameSha256"]:
                        raise ValueError("PJSR_REPLAY_FRAME")
                    def confirm_scope():
                        if hold.observe()!=image or not observe(parent_scope):
                            raise ValueError("PJSR_REPLAY_WINDOW_SCOPE")

                    expected_title = title if not lease.get("wrongTitle") else title + " other"
                    try:
                        window = window_api["find_window"](
                            child.pid,title=expected_title,class_name="Qt683QWindowIcon",
                            guard=confirm_scope,seconds=2)
                    except ValueError:
                        if lease.get("wrongTitle") and child.wait(timeout=8)!=9:
                            raise ValueError("PJSR_REPLAY_UNEXPECTED_CLOSE")
                        raise
                    if not post_close(window,0x0010,0,0):
                        raise OSError(ct.get_last_error(),"Ordinary witness close failed")
                    if child.wait(timeout=5)!=0:
                        raise ValueError("PJSR_REPLAY_CHILD_FAILURE")
                    if (hold.api.WaitForSingleObject(hold.handle,0)!=0 or not observe(parent_scope)
                            or not window_api["window_gone"](window)):
                        raise ValueError("PJSR_REPLAY_EXIT_UNVERIFIED")
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait(timeout=5)
        emit(status="FRAME_AND_EXIT_VERIFIED",qtChildCreated=True,canonicalAdmissionRequested=False,
             frameSha256=frame_pin,windowClosed=True,sourceSha256=prepared["scriptSha256"],nativeStarted=False)
except (ValueError,RuntimeError,FileNotFoundError) as error:
    emit(status="RETAINED",reason=str(error),qtChildCreated=spawned,nativeStarted=False)
    raise SystemExit(13)