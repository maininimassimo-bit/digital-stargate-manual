"""Original R4 parent for isolated, explicitly non-PixInsight replay."""
from hashlib import sha256
from time import monotonic
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

here=Path(__file__).parent
root=here.parent
sys.path.insert(0,str(here))
from original_parent import _original_parent
from chiusura import close_once

def pinned(path,wanted):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=wanted:
        raise ValueError("PJSR_REPLAY_MODULE_PIN:"+path.name)
    return raw

v351=root/"BKL046-MARS-PJSR-testimone-v351"
src=v351/"prepara_avvio.py"
pinned(src,"07f3f6cfb6ba0060f1b048d86768de601f38823a7cccd14ec1108b688e36f7ec")
sys.path.insert(0,str(v351))
from prepara_avvio import fixed_plan,PLAN
peer_module=v351/"attesta_testimone.py"
peer_api={"__file__":str(peer_module),"__name__":"witness_peer"}
exec(compile(pinned(peer_module,"044bef69585517d8a66f1450b04dcd020fc316a886189330cd37d960f12db3f6"),
             str(peer_module),"exec"),peer_api)
OriginalPeer=peer_api["OriginalPeer"]
entry_module=root/"BKL046-MARS-PJSR-ingresso-nativo-v354/ingresso.py"
entry_api={"__file__":str(entry_module),"__name__":"witness_entry"}
exec(compile(pinned(entry_module,"1bc44eecf52cab40fc201c4d319c90c0eab701051150cf0e3bd9e34384bafa25"),
             str(entry_module),"exec"),entry_api)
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
window_module=root/"BKL046-MARS-PJSR-identita-finestra-v356/finestra_nativa.py"
window_api={"__name__":"witness_window"}
exec(compile(pinned(window_module,"6cd3906cd8e75267db8061e368cdf497dd7f8ce03da73356639f840e4336c3fc"),
             str(window_module),"exec"),window_api)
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
        verify=lambda s,g:s==scope and g==grant and observe(parent_scope)
        with entry_api["prepare"](scope,grant,verified_admission=verify) as (take,prepared):
            with LocalPipe(prepared["endpoint"]) as listener:
                argv,cwd=take()
                expected=entry_api["IMAGE"]
                if Path(argv[0])!=expected or argv[1:-1]!=entry_api["FLAGS"] or not argv[-1].startswith("-r="):
                    raise ValueError("PJSR_REPLAY_ENTRY_COMMAND")
                script=argv[-1][3:]
                if Path(script).parent!=Path(cwd):
                    raise ValueError("PJSR_REPLAY_ENTRY_PATH")
                digest="0"*64 if lease.get("wrongSource") else prepared["scriptSha256"]
                child=subprocess.Popen([sys.executable,"-I","-S","-B","-u",str(qt_source),runtime,script,digest,title],
                                       cwd=cwd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                spawned=True
                try:
                    with api["LiveProcess"](child.pid) as hold:
                        image=hold.observe()
                        if image["session"]!=scope["session"]:
                            raise ValueError("PJSR_REPLAY_SESSION")
                        proof=OriginalPeer(hold,launch_facts=image,scope=scope,
                                           assert_admitted=lambda s:dict(s)==scope and observe(parent_scope))
                        child.stdin.write(b"read-entry\n")
                        child.stdin.flush()
                        try:
                            transport=listener.accept(3)
                        except TimeoutError:
                            if lease.get("wrongSource") and child.wait(timeout=2)==6:
                                raise ValueError("PJSR_REPLAY_SOURCE_REJECTED") from None
                            raise
                        frame_pin=proof.authenticate(transport,field="Witness",invocation="pipe-witness-v351",
                                      reply_sha256=prepared["intentSha256"],seconds=1)
                        if frame_pin!=prepared["frameSha256"]:
                            raise ValueError("PJSR_REPLAY_FRAME")
                        expected_title=title if not lease.get("wrongTitle") else title+" other"
                        intent=registry.parent/"close-intent.json"

                        def check_window_scope(candidate):
                            if lease.get("lostAfterIntent") and intent.exists():
                                return False
                            return dict(candidate)==scope and observe(parent_scope)

                        try:
                            window,revalidate=window_api["bind_window"](
                                hold,image,scope=scope,title=expected_title,expected_class="Qt683QWindowIcon",
                                check_admission=check_window_scope,seconds=2)
                            deadline=monotonic()+3
                            params=dict(scope=scope,grant=grant,
                                        frame_sha256="0"*64 if lease.get("wrongFrame") else frame_pin,
                                        expected_frame_sha256=prepared["frameSha256"],
                                        observed=window,revalidate=revalidate,deadline=deadline)
                            close_once(intent,**params)
                            # Revalidation uses the same bound facts. The intent must already refuse a replay.
                            try:
                                close_once(intent,**{**params,"revalidate":lambda:dict(window)})
                            except ValueError as exc:
                                if str(exc)!="PJSR_CLOSE_ALREADY_RECORDED":
                                    raise
                            else:
                                raise AssertionError("PJSR_CLOSE_REPLAY")
                        except ValueError:
                            if (lease.get("wrongTitle") or lease.get("lostAfterIntent") or lease.get("wrongFrame")) and child.wait(timeout=9)!=9:
                                raise ValueError("PJSR_REPLAY_UNEXPECTED_CLOSE")
                            raise
                        if child.wait(timeout=5)!=0:
                            raise ValueError("PJSR_REPLAY_CHILD_FAILURE")
                        if (hold.api.WaitForSingleObject(hold.handle,0)!=0 or not observe(parent_scope)
                                or window_api["user"].IsWindow(window["hwnd"])):
                            raise ValueError("PJSR_REPLAY_EXIT_UNVERIFIED")
                finally:
                    if child.poll() is None:
                        child.kill()
                        child.wait(timeout=5)
        emit(status="FRAME_AND_EXIT_VERIFIED",qtChildCreated=True,canonicalAdmissionRequested=False,renderedScriptReadByWitness=True,closeOnceVerified=True,
             frameSha256=frame_pin,windowClosed=True,sourceSha256=prepared["scriptSha256"],nativeStarted=False)
except (ValueError,RuntimeError,FileNotFoundError) as error:
    emit(status="RETAINED",reason=str(error),qtChildCreated=spawned,nativeStarted=False)
    raise SystemExit(13)