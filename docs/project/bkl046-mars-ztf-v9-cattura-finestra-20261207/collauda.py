"""Exercise the transcript-to-window path with a real Qt witness."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from applicazione import ApplicationSupervisor, observe_spawn
from chiusura_padre import close_from_parent
from conferma import wire, OPERATION
from finestra_nativa import user


def h(raw):
    return sha256(raw).hexdigest()


def transcript(scope, original, invocation, mode):
    common={**{key:scope[key] for key in
        ("operation","request","reservation","session","nonce","descriptorSha256")},"field":"M20","invocation":invocation}
    continuation=wire(dict(common,schema="BKL046_ZTF_M20_CONTINUATION_START_V1",sequence=2,
        orionProofSha256="a"*64,treatmentSha256="b"*64,grantSha256="c"*64))
    common["continuationStartSha256"]=h(continuation)

    def pin(index,digest):
        return dict(objectId=f"ntfs:{1:016x}:{index:032x}",byteLength=256,sha256=digest*64)

    claim=wire(dict(common,schema="BKL046_ZTF_M20_TERMINAL_CLAIM_V2",attempted=True,
        modelValid=False,unexpectedModelFile=False,treatmentPublished=False,startOrdinal=1,endOrdinal=2,
        artifacts=dict(before=pin(1,"a"),after=pin(2,"a"),console=pin(3,"b"))))
    receipt=wire(dict(common,schema="BKL046_ZTF_M20_TERMINAL_RECEIPT_V2",
        claimSha256=h(claim),outcome="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW"))
    readback=wire(dict(common,schema="BKL046_ZTF_M20_TERMINAL_RECEIPT_READ_V2",
        receiptSha256=h(receipt) if mode!="badReadback" else "0"*64))
    return wire(dict(original,schema="BKL046_ZTF_M20_PARENT_TRANSCRIPT_V3",
        continuation=continuation.decode("ascii"),claim=claim.decode("ascii"),receipt=receipt.decode("ascii"),
        readback=readback.decode("ascii"),signedBindingSha256=scope["bindingSha256"]))


def check(mode, base):
    reservation=str(uuid4())
    root=base/reservation
    root.mkdir()
    frame=root/"frame.png"
    title="DSG MARS/ZTF testimone "+reservation[:8]
    witness=subprocess.Popen([sys.executable,"-I","-S","-B",str(HERE/"testimone.py"),
        "C:/Program Files/DSG-MARS-UI-v11/qt-runtime",str(frame),title,"ordinary"],
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    observed=observe_spawn(witness)
    signer=None
    try:
        shown=json.loads(witness.stdout.readline())
        assert shown["pid"]==witness.pid
        scope=dict(operation=OPERATION,reservation=reservation,request="testimone-terminale",
            nonce=uuid4().hex,session=observed.session,bindingSha256="c"*64,
            descriptorSha256=h((HERE/"descrittore.json").read_bytes()),slot=1)
        admitted={key:scope[key] for key in ("operation","reservation","session")}

        app=ApplicationSupervisor.__new__(ApplicationSupervisor)
        app.process=witness
        app._witness=observed
        original=app.observe()
        metadata={**original,"hwnd":shown["hwnd"],"reservation":reservation,"request":scope["request"]}
        terminal_raw=transcript(scope,{**original,"pid":original["pid"]+(mode=="foreignPid")},
                                "fixture-M20",mode)
        calls=[]
        original_terminal=terminal_raw

        class Terminal:
            def read_transcript(self):
                return terminal_raw

        signer=subprocess.Popen([sys.argv[1],str(HERE/"autorita-testimone.cjs"),str(HERE/"testimone.py")],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)

        def ask(command,**kwargs):
            calls.append(command)
            signer.stdin.write(json.dumps(dict(command=command,**kwargs))+"\n")
            signer.stdin.flush()
            received=json.loads(signer.stdout.readline())
            if received["reason"] is not None:
                raise ValueError(received["reason"])
            return received["result"]

        def authorize(request):
            decoded=json.loads(original_terminal)
            attestation={**scope,"receiptSha256":h(decoded["receipt"].encode("ascii")),
                "readbackVerified":True,"receiptReadSha256":h(decoded["readback"].encode("ascii")),
                "continuationStartSha256":h(decoded["continuation"].encode("ascii")),
                "outcome":"NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW"}
            assert ask("init",request=request,identity={**original,"hwnd":shown["hwnd"],
                "originalHandleVerified":True},terminal=attestation) is True
            return ask("authorize",request=request,deny=False)

        def consume(proof,request):
            nonlocal terminal_raw
            result=ask("consume",permission=proof,request=request)
            if mode=="changedAfterPermit":
                terminal_raw+=b" "
            return result

        proof=reason=None
        try:
            proof=close_from_parent(root=root,scope=scope,invocation="fixture-M20",application=app,
                terminal=Terminal(),node=sys.argv[1],read_live=lambda:dict(admitted),admitted=admitted,
                title=title,expected_class=None,
                authorize=authorize,consume=consume,exit_seconds=4)
        except ValueError as exc:
            reason=str(exc)
        if mode=="ordinary":
            assert reason is None and proof and proof["pid"]==shown["pid"] and not user.IsWindow(shown["hwnd"])
            assert ask("release",proof=proof,exitVerified=app.verify_exit()["exitCode"]==0)["action"]=="RELEASE"
            assert (root/"close-intent.json").exists()
        else:
            assert reason==("ZTF_CLOSE_PARENT_TRANSCRIPT_DRIFT" if mode=="changedAfterPermit"
                            else "ZTF_CLOSE_PARENT_TERMINAL_VERIFICATION"),(mode,reason)
            assert proof is None and witness.poll() is None and user.IsWindow(shown["hwnd"])
            assert (root/"close-intent.json").exists()==(mode=="changedAfterPermit")
        return dict(case=mode,reason=reason,permitConsumed="consume" in calls,
                    ordinaryExitVerified=proof is not None,fixtureRelease="release" in calls,
                    supervisorCaptured=proof is not None and proof["frameSha256"]!=h(frame.read_bytes()))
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


with tempfile.TemporaryDirectory(prefix="lab-terminale-",dir=HERE) as name:
    cases=[check(mode,Path(name)) for mode in ("ordinary","badReadback","foreignPid","changedAfterPermit")]
print(json.dumps(dict(cases=cases,realQtWindows=True,fixtureTerminal=True,
    fixtureEd25519Permits=True,canonicalReleaseSent=False,pixInsightStarted=False)))
