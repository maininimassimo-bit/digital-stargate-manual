"""Exercise one signed ordinary close against a real Qt window in DSG-Shared."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from time import monotonic
from uuid import uuid4

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from applicazione import observe_spawn,verify_spawn_exit
from chiusura import close_native_once,OPERATION
from finestra_nativa import bind_window,user
NODE=sys.argv[1]
QT="C:/Program Files/DSG-MARS-UI-v11/qt-runtime"

def check(mode,base):
    identifier=str(uuid4())
    root=base/identifier
    root.mkdir()
    frame=root/"frame.png"
    title="DSG MARS/ZTF testimone "+identifier[:8]
    witness=subprocess.Popen([sys.executable,"-I","-S","-B",str(HERE/"testimone.py"),
        QT,str(frame),title,mode],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    observed=observe_spawn(witness)
    signer=None
    try:
        shown=json.loads(witness.stdout.readline())
        assert shown["pid"]==witness.pid
        frame_bytes=frame.read_bytes()
        assert frame_bytes.startswith(b"\x89PNG\r\n\x1a\n") and len(frame_bytes)>1000
        fresh_terminal=True
        authority_calls=[]
        fields=dict(operation=OPERATION,reservation=identifier,request="testimone-chiusura",
            nonce=uuid4().hex,session=observed.session,bindingSha256="c"*64,
            descriptorSha256="3ff4d09d4eccf9226f5fbd16fc0810e10f5fbd16fc0810e10f0d8a1a737d5f".replace(
                "f5fbd16fc0810e10","b9d6d4b0"))
        descriptor=json.loads((HERE/"descrittore.json").read_bytes())
        assert descriptor["operation"]==OPERATION
        fields["descriptorSha256"]=sha256((HERE/"descrittore.json").read_bytes()).hexdigest()
        fields["slot"]=1

        def observe():
            observed.check()
            return dict(pid=observed.pid,creationFiletime=str(observed.creation),session=observed.session)

        class WindowObserver:
            def observe(self):
                return observe()

        current=observe()
        window,revalidate=bind_window(WindowObserver(),current,scope=fields,title=title,
            check_admission=lambda candidate:candidate==fields,seconds=2)
        assert window["hwnd"]==shown["hwnd"]
        request={**fields,**current,"action":"CLOSE_NATURAL","hwnd":window["hwnd"],
            "frameSha256":sha256(frame_bytes).hexdigest(),"terminalSha256":"d"*64}
        terminal={**fields,"receiptSha256":request["terminalSha256"],"readbackVerified":True,
            "receiptReadSha256":"e"*64,"continuationStartSha256":"f"*64,
            "outcome":"NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW"}
        identity={**current,"hwnd":window["hwnd"],"originalHandleVerified":True}
        frame_scope={**current,"hwnd":window["hwnd"],"request":fields["request"],"reservation":identifier}
        signer=subprocess.Popen([NODE,str(HERE/"autorita-testimone.cjs"),str(HERE/"testimone.py")],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)

        def ask(command,**kwargs):
            authority_calls.append(command)
            signer.stdin.write(json.dumps(dict(command=command,**kwargs))+"\n")
            signer.stdin.flush()
            received=json.loads(signer.stdout.readline())
            if received["reason"] is not None:
                raise ValueError(received["reason"])
            return received["result"]

        assert ask("init",request=request,identity=identity,terminal=terminal) is True

        def read_terminal():
            return dict(terminal,readbackVerified=fresh_terminal)

        def read_frame():
            data=frame.read_bytes()
            return (data+b"alterazione" if mode=="frameChanged" else data),frame_scope.copy()

        def authorize(candidate):
            return ask("authorize",request=candidate,deny=mode=="badPermit")

        def consume(permission,candidate):
            nonlocal fresh_terminal
            result=ask("consume",permission=permission,request=candidate)
            if mode=="lostAfterIntent":
                fresh_terminal=False
            return result

        def wait_exit():
            witness.wait(timeout=1 if mode=="ignored" else 4)
            return verify_spawn_exit(witness,observed)

        intent=root/"close-intent.json"
        if mode=="existingIntent":
            intent.write_bytes(b"prior intent")
        actual=request | {"hwnd":request["hwnd"]+1} if mode=="foreignHwnd" else request
        proof=reason=None
        try:
            proof=close_native_once(root=root,request=actual,observe_application=observe,
                revalidate_window=revalidate,read_terminal=read_terminal,read_frame=read_frame,
                authorize=authorize,consume=consume,wait_exit=wait_exit,deadline=monotonic()+8)
        except (ValueError,subprocess.TimeoutExpired) as exc:
            reason="WINDOW_EXIT_TIMEOUT" if isinstance(exc,subprocess.TimeoutExpired) else str(exc)
        released=False
        if mode=="ordinary":
            assert reason is None and proof and proof["pid"]==shown["pid"] and not user.IsWindow(shown["hwnd"])
            release=ask("release",proof=proof,exitVerified=verify_spawn_exit(witness,observed)["exitCode"]==0)
            released=release["action"]=="RELEASE" and release["reservation"]==identifier
            assert released and intent.exists()
        else:
            expected={"existingIntent":"ZTF_CLOSE_ALREADY_RECORDED","badPermit":"MARS_AUTH_ACTION_PACKET_SCOPE",
                "lostAfterIntent":"ZTF_CLOSE_TERMINAL","foreignHwnd":"ZTF_CLOSE_WINDOW",
                "frameChanged":"ZTF_CLOSE_FRAME","ignored":"WINDOW_EXIT_TIMEOUT"}
            assert reason==expected[mode] and proof is None and witness.poll() is None and user.IsWindow(shown["hwnd"]),(mode,reason)
            if mode=="existingIntent":
                assert intent.read_bytes()==b"prior intent"
        return dict(case=mode,reason=reason,intent=intent.exists(),signedPermitConsumed="consume" in authority_calls,
            verifiedOrdinaryExit=proof is not None,fixtureReleaseAuthorized=released,checkedRealWindow=True)
    finally:
        if signer is not None:
            signer.stdin.close()
            signer.stdin=None
            error=signer.communicate(timeout=5)[1]
            assert signer.returncode==0 and not error,error
        if witness.poll() is None:
            witness.terminate()
        witness.wait(timeout=5)
        observed.close()


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="close-ztf-",dir=HERE) as name:
        modes=("ordinary","existingIntent","badPermit","lostAfterIntent","foreignHwnd","frameChanged","ignored")
        cases=[check(mode,Path(name)) for mode in modes]
    print(json.dumps(dict(cases=cases,windowsAndHandlesReal=True,fixtureEd25519Permits=True,
        terminalAndR4AdmissionSimulated=True,canonicalReleaseSent=False,pixInsightStarted=False),indent=2))