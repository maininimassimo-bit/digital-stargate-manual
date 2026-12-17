"""Exercise the local bridge with a distinct real Node process and fixture permits."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from autorita_delegata import DelegatedAuthority
from conferma import wire,OPERATION

def h(raw):
    return sha256(raw).hexdigest()


def scenario(mode,root):
    root.mkdir()
    reservation=str(uuid4())
    admission=dict(operation=OPERATION,reservation=reservation,session=2,originalParentPid=100,
                   activeSha256="a"*64,originalSha256="b"*64)
    scope=dict(operation=OPERATION,reservation=reservation,session=2,request="testimone",
        nonce=uuid4().hex,slot=1,bindingSha256="c"*64,descriptorSha256=h((HERE/"descrittore.json").read_bytes()))
    invocation="test-M20"
    original=dict(pid=101,creationFiletime="134400010000000000",session=2)
    common={**{key:scope[key] for key in ("operation","reservation","session","request","nonce","descriptorSha256")},
            "invocation":invocation,"field":"M20"}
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
    readback=wire(dict(common,schema="BKL046_ZTF_M20_TERMINAL_RECEIPT_READ_V2",receiptSha256=h(receipt)))
    transcript=wire(dict(original,schema="BKL046_ZTF_M20_PARENT_TRANSCRIPT_V3",
        continuation=continuation.decode("ascii"),claim=claim.decode("ascii"),receipt=receipt.decode("ascii"),
        readback=readback.decode("ascii"),signedBindingSha256=scope["bindingSha256"]))
    descriptor=json.loads((HERE/"descrittore.json").read_bytes())
    start=dict(action="START_NATIVE",operation=OPERATION,reservation=reservation,session=2,slot=1,profileSlot=221,
        bindingSha256=scope["bindingSha256"],entrySha256=descriptor["pjsrSha256"],
        argvSha256="e"*64,startupScriptSha256="f"*64)
    close=dict(scope,**{key:value for key,value in original.items() if key!="session"},action="CLOSE_NATURAL",
               hwnd=111,terminalSha256=h(receipt),frameSha256="c"*64)
    fixture=subprocess.run([sys.argv[1],str(HERE/"materiale-testimone.cjs")],
        input=wire(dict(directory=str(root),start=start,close=close)),capture_output=True,check=True,timeout=10)
    data=json.loads(fixture.stdout)
    expected_exit={key:close[key] for key in ("reservation","terminalSha256","frameSha256","pid","creationFiletime")}
    expected_exit.update(exitCode=0,windowGone=True,originalHandleVerified=True)
    observed={**original,"hwnd":close["hwnd"],"originalHandleVerified":True}
    child=subprocess.Popen([sys.argv[1],str(HERE/"ponte-stdio.cjs")],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)

    def fetch(request):
        return b64decode(data["packets"][("START_NATIVE","CLOSE_NATURAL").index(request["action"])],validate=True)

    try:
        bridge=DelegatedAuthority(child,data["configuration"],read_live=lambda:dict(admission),
            original_window=lambda hwnd:dict(observed),verify_exit=lambda proof:proof==expected_exit,
            fetch_packet=fetch,invocation=invocation)
        assert bridge.acquire()["action"]=="ACQUIRE"
        assert bridge.bind_prepared_start(lambda:dict(start))
        contender=dict(start)
        if mode=="foreignArgv":
            contender["argvSha256"]="0"*64
        reason=None
        decision=None
        try:
            proof=bridge.authorize_start(contender)
            assert bridge.consume_start(proof,contender)
            assert bridge.bind_terminal_source(lambda:transcript,lambda:dict(original))
            proof=bridge.authorize_close(close)
            if mode=="changedTranscript":
                transcript+=b" "
            assert bridge.consume_close(proof,close)
            decision=bridge.authorize_release(expected_exit)
        except ValueError as exc:
            reason=str(exc)
        if mode=="ordinary":
            assert reason is None and decision["action"]=="RELEASE" and decision["reservation"]==reservation
            assert bridge.shutdown()
        else:
            assert reason=={"foreignArgv":"MARS_AUTH_START_SCOPE","changedTranscript":"M20_READER_PACKET_PIN"}[mode],reason
            assert decision is None
        return dict(case=mode,reason=reason,releaseDecisionVerified=decision is not None)
    finally:
        if child.stdin is not None:
            child.stdin.close()
        if child.poll() is None:
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=5)


with tempfile.TemporaryDirectory(prefix="lab-ponte-",dir=HERE) as name:
    cases=[scenario(mode,Path(name)/mode) for mode in ("ordinary","foreignArgv","changedTranscript")]
print(json.dumps(dict(cases=cases,realNodeBridge=True,fixtureEd25519=True,productionSignerConnected=False,
                      canonicalRegistryWritten=False,pixInsightStarted=False)))
