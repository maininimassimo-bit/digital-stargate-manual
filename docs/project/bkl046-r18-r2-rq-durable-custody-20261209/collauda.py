"""Qualify RQ contention and fail-closed recovery around the signing boundary."""
import base64
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parent
GUARD=ROOT/"custode-fixture.py"
CODE=GUARD.read_bytes()
assert sha256(CODE).hexdigest()=="f05be3f1e619855d86f4cf8eee3f60b0c21c8396a9c33715825c8654e8c61887"
SCOPE={"__name__":"test_helper","__file__":str(GUARD)}
exec(compile(CODE,str(GUARD),"exec"),SCOPE)
node,exact,lock_identity=(SCOPE[key] for key in ("NODE","exact","pin"))
NODE_CODE=exact(ROOT/"firmatario-fixture.cjs",SCOPE["WORKER_PIN"]).decode("ascii")
dll=ct.WinDLL("kernel32",use_last_error=True)
open_process=dll.OpenProcess
open_process.argtypes=[w.DWORD,w.BOOL,w.DWORD]
open_process.restype=w.HANDLE
wait=dll.WaitForSingleObject
wait.argtypes=[w.HANDLE,w.DWORD]
wait.restype=w.DWORD
terminate=dll.TerminateProcess
terminate.argtypes=[w.HANDLE,w.UINT]
terminate.restype=w.BOOL
get_exit_code=dll.GetExitCodeProcess
get_exit_code.argtypes=[w.HANDLE,ct.POINTER(w.DWORD)]
get_exit_code.restype=w.BOOL
close=dll.CloseHandle
close.argtypes=[w.HANDLE]
close.restype=w.BOOL


def until(read,seconds):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        try:
            return read()
        except (FileNotFoundError,json.JSONDecodeError):
            time.sleep(.025)
    raise TimeoutError("Fixture handshake deadline")


def invocations(root):
    path=root/"invocations.log"
    return len(path.read_text().splitlines()) if path.exists() else 0


def damage_bundle(mode,original,root,node):
    if mode=="recovery-truncated":
        return original[:len(original)//2]
    packed=json.loads(original)
    if mode=="recovery-changed-intent":
        wire=base64.b64decode(packed["intent"],validate=True)
        changed=wire.replace(b"BEFORE_SIGN",b"AFTER_SIGN")
        assert changed!=wire
        packed["intent"]=base64.b64encode(changed).decode("ascii")
    else:
        source=exact(ROOT/"custodia-avvio.cjs","6457c5f86eb1d9fb0b54d4da2da0ccb35bd575f82b1c216c731c92c1063bbb4a").decode("ascii")
        launch=json.loads(base64.b64decode(packed["launch"],validate=True))
        launch["body"]["creationFiletime"]=str(int(launch["body"]["creationFiletime"])+1)
        raw=json.dumps(launch["body"],sort_keys=True,separators=(",",":")).encode("ascii")
        changed=subprocess.run([str(node),"-e",source,"custody-sign",str(root),""],
                               input=raw,capture_output=True,check=True,timeout=8).stdout
        assert changed!=base64.b64decode(packed["launch"],validate=True)
        packed["launch"]=base64.b64encode(changed).decode("ascii")
    return json.dumps(packed,sort_keys=True,separators=(",",":")).encode("ascii")


def exercise(mode):
    with tempfile.TemporaryDirectory(prefix="replica-",dir=ROOT) as folder:
        root=Path(folder).resolve()
        assert root.parent==ROOT
        for role in ("arb","rq"):
            (root/role).mkdir()
        (root/"rq.lock").touch(exist_ok=False)
        if mode == "wrong-witness-object":
            (root/"decoy.lock").touch(exist_ok=False)
        if mode == "linked-witness-lock":
            os.link(root/"rq.lock", root/"alias.lock")
        identity=lock_identity(root)
        subprocess.run([str(node),"-e",NODE_CODE,"prepare",str(root),str(ROOT)],check=True,timeout=12)
        context=(root/"public-context.json").read_bytes()
        anchor=sha256(context).hexdigest()
        state=json.loads(context)
        arb=root/"arb"/(state["batch"]+".json")
        before_arb=arb.read_bytes()
        assert sha256(before_arb).hexdigest()==state["arbReceiptSha256"]
        intent=root/"rq"/(state["batch"]+".intent")
        receipt=root/"rq"/(state["batch"]+".json")

        def command(phase):
            code=f"__file__={str(GUARD)!r}\n"+CODE.decode()
            return [sys.executable,"-I","-S","-B","-c",code,phase,str(root),*identity,"inherit",anchor]

        def contender():
            response=subprocess.run(command("issue"),capture_output=True,check=True,timeout=10)
            return json.loads(response.stdout)

        def independent_read():
            call=subprocess.run([str(node),"-e",NODE_CODE,"read-attestation",str(root),str(ROOT),anchor],
                                capture_output=True,check=True,timeout=8)
            result=json.loads(call.stdout)
            assert result["hold"] and not result["retryAllowed"] and not result["releaseAllowed"]
            return result

        rejected={"wrong-witness-parent":b"WITNESS_PARENT_MISMATCH",
                  "wrong-witness-lock":b"WITNESS_LOCK_IDENTITY",
                  "wrong-witness-decision":b"WITNESS_INTENT_DIFFERS",
                  "wrong-witness-object":b"WITNESS_NAMED_FILE_ID_MISMATCH",
                  "linked-witness-lock":b"WITNESS_LOCK_OBJECT_TYPE",
                  "wrong-launch-created":b"WITNESS_PARENT_CREATED_MISMATCH",
                  "wrong-launch-pid":b"RQ_LAUNCH_PID",
                  "missing-launch":b"RQ_LAUNCH_FRAME_LENGTH",
                  "altered-launch-signature":b"RQ_LAUNCH_CUSTODIAN_SIGNATURE",
                  "foreign-launch-key":b"RQ_LAUNCH_CUSTODIAN_SIGNATURE",
                  "wrong-launch-context":b"RQ_LAUNCH_KERNEL_OR_CONTEXT_MISMATCH"}
        if mode in rejected:
            result=subprocess.run(command(mode),capture_output=True,timeout=12)
            assert result.returncode!=0 and not result.stdout and rejected[mode] in result.stderr, result.stderr[-3000:]
            assert not intent.exists() and not receipt.exists() and invocations(root)==0
            assert arb.read_bytes()==before_arb and lock_identity(root)==identity
            return dict(mode=mode,witnessRejected=True,reason=rejected[mode].decode(),
                        noIntentPublished=True,noRQReceiptPublished=True,signingInvocations=0,arbReceiptPreserved=True)

        worker=None
        with (root/"guard.log").open("xb") as log:
            guard=subprocess.Popen(command(mode),stdout=log,stderr=log)
            try:
                ready=until(lambda:json.loads((root/"ready.json").read_bytes()),8)
                assert ready["checkpoint"]==mode
                worker=open_process(0x101001,False,ready["pid"])
                if not worker:
                    raise ct.WinError(ct.get_last_error())
                assert wait(worker,0)==258
                original_intent=intent.read_bytes()
                bundle=json.loads(original_intent)
                intent_doc=json.loads(base64.b64decode(bundle["intent"],validate=True))["body"]
                assert intent_doc["phase"]=="BEFORE_SIGN"
                assert independent_read()=={
                    "status":"SIGNING_OUTCOME_UNCERTAIN","authenticatedIntent":True,"authenticatedCustody":True,
                    "hold":True,"retryAllowed":False,"releaseAllowed":False}
                assert (intent_doc["role"], intent_doc["batchSha256"])==("RQ",state["batch"])
                assert not receipt.exists()
                expected_calls=0 if mode=="before-sign" else 1
                assert invocations(root)==expected_calls
                assert contender()=={"status":"BUSY","win32":32}
                if mode=="held":
                    guard.kill()
                    guard.wait(timeout=5)
                    assert wait(worker,0)==258 and contender()=={"status":"BUSY","win32":32}
                    (root/"continue").touch(exist_ok=False)
                    assert wait(worker,5000)==0
                    published=until(lambda:json.loads((root/"published.json").read_bytes()),4)
                    assert published["status"]=="PUBLISHED" and receipt.is_file()
                    surviving=receipt.read_bytes()
                    assert sha256(surviving).hexdigest()==published["receiptSha256"]
                    signed_body=json.loads(surviving)["body"]
                    assert signed_body["signedArbSha256"]==state["arbReceiptSha256"]
                    assert sha256(json.dumps(signed_body,sort_keys=True,separators=(",",":")).encode()).hexdigest()==intent_doc["bodySha256"]
                    assert contender()["status"]=="EXISTING" and receipt.read_bytes()==surviving
                    assert independent_read()=={"status":"RECEIPT_VERIFIED","authenticatedIntent":True,"authenticatedCustody":True,
                        "hold":True,"retryAllowed":False,"releaseAllowed":False,
                        "receiptSha256":sha256(surviving).hexdigest()}
                    result=dict(mode=mode,guardKilled=True,signerKilled=False,
                                contenderDuringGuardLoss="BUSY",recovery="EXISTING",receiptPublished=True,intentMatchesReceiptBody=True)
                else:
                    if not terminate(worker,74):
                        raise ct.WinError(ct.get_last_error())
                    assert wait(worker,5000)==0
                    exit_code=w.DWORD()
                    assert get_exit_code(worker,ct.byref(exit_code)) and exit_code.value==74
                    assert guard.wait(timeout=5)!=0
                    assert lock_identity(root)==identity
                    if mode.startswith("recovery-"):
                        damaged = damage_bundle(mode,original_intent,root,node)
                        intent.write_bytes(damaged)
                        for _ in range(2):
                            assert independent_read()==dict(status="EVIDENCE_REJECTED",phase="CUSTODY",
                                authenticatedCustody=False,hold=True,retryAllowed=False,releaseAllowed=False)
                            assert contender()==dict(status="EVIDENCE_REJECTED",hold=True,retryAllowed=False)
                        assert invocations(root)==expected_calls and not receipt.exists()
                        assert intent.read_bytes()==damaged and arb.read_bytes()==before_arb
                        return dict(mode=mode,custodyRejected=True,evidencePreserved=True,receiptPublished=False,
                                    arbReceiptPreserved=True,signingInvocations=expected_calls,retryAllowed=False)
                    for _ in range(2):
                        assert contender()=={"status":"SIGNING_OUTCOME_UNCERTAIN","hold":True,"retryAllowed":False}
                    assert not receipt.exists()
                    assert independent_read()=={
                        "status":"SIGNING_OUTCOME_UNCERTAIN","authenticatedIntent":True,"authenticatedCustody":True,
                        "hold":True,"retryAllowed":False,"releaseAllowed":False}
                    result=dict(mode=mode,guardKilled=False,signerKilled=True,
                                contenderDuringGuardLoss=None,recovery="SIGNING_OUTCOME_UNCERTAIN",
                                recoveryRepeatedWithoutSigning=True,receiptPublished=False,signerExitCode=exit_code.value)
                assert invocations(root)==expected_calls and intent.read_bytes()==original_intent
                assert arb.read_bytes()==before_arb and lock_identity(root)==identity
                result.update(signingInvocations=expected_calls,intentPreserved=True,independentlyAuthenticatedIntent=True,
                              arbReceiptPreserved=True,sameLockReopened=True,independentlyAuthenticatedCustody=True)
                return result
            finally:
                if not (root/"continue").exists():
                    (root/"continue").touch(exist_ok=False)
                if worker:
                    wait(worker,15500)
                    close(worker)
                if guard.poll() is None:
                    try:
                        guard.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        guard.kill()
                        guard.wait(timeout=5)


if __name__=="__main__":
    print(json.dumps({"schema":"BKL046_R18_R2_RQ_WITNESS_CUSTODY_AUTHORITY_FIXTURE_V6",
                      "cases":[exercise("held"),exercise("before-sign"),exercise("after-sign"),
                               exercise("wrong-witness-parent"),exercise("wrong-witness-lock"),
                               exercise("wrong-witness-decision"),exercise("wrong-witness-object"),
                               exercise("linked-witness-lock"),exercise("wrong-launch-created"),
                               exercise("wrong-launch-pid"),exercise("missing-launch"),
                               exercise("altered-launch-signature"),exercise("foreign-launch-key"),
                               exercise("wrong-launch-context"),exercise("recovery-replaced-launch"),
                               exercise("recovery-changed-intent"),exercise("recovery-truncated")],
                      "role":"RQ","ephemeralKeysOnly":True,"productionQualified":False,
                      "canonicalRegistryAccessed":False,"admissionRequested":False,"pixInsightStarted":False},
                      sort_keys=True,indent=2))