"""Qualify RQ contention and fail-closed recovery around the signing boundary."""
import base64
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parent
ACL_PATH=Path("O:/BKL046-R18-R2-Custodia-ACL-Token-Ristretti-20261209/collauda.py")
ACL_PIN="a8f8035a223cdcf9fdc84d824dbb500f0d647ae9d365f710d953d11adf4408ce"
ACL={"__name__":"journal_acl","__file__":str(ACL_PATH)}
acl_source=ACL_PATH.read_bytes()
assert sha256(acl_source).hexdigest()==ACL_PIN
exec(compile(acl_source,str(ACL_PATH),"exec"),ACL)
GUARD=ROOT/"custode-fixture.py"
CODE=GUARD.read_bytes()
assert sha256(CODE).hexdigest()=="e35d8bb5b82922e41c21c044642393ec00b7fe32380ec86388c4dea73c6ce390"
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


def verify_inherited_runtime(process,values):
    _,api=SCOPE["adapter"]()
    dup=dll.DuplicateHandle
    dup.argtypes=[w.HANDLE,w.HANDLE,w.HANDLE,ct.POINTER(w.HANDLE),w.DWORD,w.BOOL,w.DWORD]
    dup.restype=w.BOOL
    current=dll.GetCurrentProcess
    current.restype=w.HANDLE
    with SCOPE["runtime_holds"]() as paths:
        if len(values)!=len(paths) or len(set(values))!=len(paths):
            raise ValueError("Runtime hold handles differ")
        for value,path in zip(values,paths,strict=True):
            copy=w.HANDLE()
            if not dup(process,int(value),current(),ct.byref(copy),0,False,2):
                raise ct.WinError(ct.get_last_error())
            try:
                if SCOPE["identity"](api,copy)!=SCOPE["identity"](api,path):
                    raise ValueError("Inherited runtime identity differs")
            finally:
                api.close_handle(copy)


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


def abort_signer(worker,guard):
    if not terminate(worker,74):
        raise ct.WinError(ct.get_last_error())
    assert wait(worker,5000)==0
    code=w.DWORD()
    assert get_exit_code(worker,ct.byref(code)) and code.value==74
    assert guard.wait(timeout=5)!=0
    return code.value


def exercise(mode):
    external_base=Path(os.environ["LOCALAPPDATA"]).resolve(strict=True)
    assert external_base.drive.upper()=="C:"
    with (tempfile.TemporaryDirectory(prefix="replica-",dir=ROOT) as folder,
          tempfile.TemporaryDirectory(prefix="rq-anchor-",dir=external_base) as anchor_folder,
          tempfile.TemporaryDirectory(prefix="rq-rollback-log-",dir=external_base) as log_folder):
        root=Path(folder).resolve()
        external=Path(anchor_folder).resolve(strict=True)
        log_root=Path(log_folder).resolve(strict=True)
        journal=log_root/"journal.log"
        journal.touch(exist_ok=False)
        identity_on_worker=journal.stat()
        roles=["S-1-5-21-"+"-".join(str(secrets.randbits(32)) for _ in range(3))+"-1001" for _ in range(2)]
        custodian_sid,rq_sid=roles
        meta=dict(folder=str(log_root),custodianSid=custodian_sid,rqSid=rq_sid,
                  workerIdentity=dict(volume=str(identity_on_worker.st_dev),inode=str(identity_on_worker.st_ino)))
        assert root.stat().st_dev!=external.stat().st_dev
        assert root.parent==ROOT
        for role in ("arb","rq"):
            (root/role).mkdir()
        (root/"rq.lock").touch(exist_ok=False)
        if mode == "wrong-witness-object":
            (root/"decoy.lock").touch(exist_ok=False)
        if mode == "linked-witness-lock":
            os.link(root/"rq.lock", root/"alias.lock")
        identity=lock_identity(root)
        subprocess.run([str(node),"-e",NODE_CODE,"prepare",str(root),str(ROOT),str(external),
                        json.dumps(meta,separators=(",",":"))],check=True,timeout=12)
        ACL["protect"](log_root,ACL["owner_sid"](),custodian_sid,rq_sid,(0x1200A9,0x1200A9),inherit=True)
        ACL["protect"](journal,ACL["owner_sid"](),custodian_sid,rq_sid,(0x1200AD,0x1200A9))
        initial_journal=journal.read_bytes()
        context=(root/"public-context.json").read_bytes()
        anchor=sha256(context).hexdigest()
        state=json.loads(context)
        arb=root/"arb"/(state["batch"]+".json")
        before_arb=arb.read_bytes()
        assert sha256(before_arb).hexdigest()==state["arbReceiptSha256"]
        intent=root/"rq"/(state["batch"]+".intent")
        receipt=root/"rq"/(state["batch"]+".json")
        mirror=external/"before-sign.intent"
        marker=external/"provision.json"
        initial_provision=marker.read_bytes()
        permit_ready=external/"permit-ready.json"
        permit_spent=external/"permit-spent.json"
        original_grant=permit_ready.read_bytes()
        grant_id=permit_ready.stat().st_ino
        assert not permit_spent.exists()
        assert state["external"]["path"]==str(external)

        def command(phase):
            code=f"__file__={str(GUARD)!r}\n"+CODE.decode()
            return [sys.executable,"-I","-S","-B","-c",code,phase,str(root),*identity,"inherit",anchor]

        def contender():
            response=subprocess.run(command("issue"),capture_output=True,check=True,timeout=10)
            return json.loads(response.stdout)

        def independent_read():
            with SCOPE["runtime_holds"]():
                call=subprocess.run([str(node),"-e",NODE_CODE,"read-attestation",str(root),str(ROOT),anchor],
                                    capture_output=True,check=True,timeout=8)
            result=json.loads(call.stdout)
            assert result["hold"] and not result["retryAllowed"] and not result["releaseAllowed"]
            return result

        def assert_recovery_rejected(phase):
            for _ in range(2):
                assert independent_read()==dict(status="EVIDENCE_REJECTED",phase=phase,
                    authenticatedCustody=False,hold=True,retryAllowed=False,releaseAllowed=False)
                assert contender()==dict(status="EVIDENCE_REJECTED",hold=True,retryAllowed=False)

        if mode=="worker-source-replacement":
            worker=Path("O:/BKL046-R18-R2-Custodia-Registro-Consumo-20261209/collauda.py")
            raw=exact(worker,"3aeee569c0f38ca86701578f2db08d8b3dfb72c6144f79569348d9746274399b")
            with (root/"journal-worker.py").open("xb") as file:
                file.write(raw)
            probe=ROOT/"collauda-worker.cjs"
            exact(probe,"9b167e89ec8614aeae53d1a0dd406b3b8c6b12bbb012cd049371ff82eea0567c")
            with SCOPE["runtime_holds"]():
                actual=subprocess.run([str(node),str(probe),str(root),str(root/"public-context.json")],
                                      capture_output=True,check=True,timeout=12)
            evidence=json.loads(actual.stdout)
            assert evidence==dict(verifiedBytesExecuted=True,replacementRefusedOnFreshRead=True)
            assert not receipt.exists() and not intent.exists() and invocations(root)==0
            assert arb.read_bytes()==before_arb and journal.read_bytes()==initial_journal
            return dict(mode=mode,signingInvocations=0,**evidence)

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
            assert not intent.exists() and not receipt.exists() and not mirror.exists() and invocations(root)==0
            assert permit_ready.read_bytes()==original_grant and not permit_spent.exists()
            assert journal.read_bytes()==initial_journal
            assert arb.read_bytes()==before_arb and lock_identity(root)==identity
            return dict(mode=mode,witnessRejected=True,reason=rejected[mode].decode(),
                        noIntentPublished=True,noRQReceiptPublished=True,signingInvocations=0,arbReceiptPreserved=True)

        worker=None
        with (root/"guard.log").open("xb") as log:
            guard=subprocess.Popen(command(mode),stdout=log,stderr=log)
            try:
                ready=until(lambda:json.loads((root/"ready.json").read_bytes()),8)
                assert ready["checkpoint"]==mode
                worker=open_process(0x101041,False,ready["pid"])
                if not worker:
                    raise ct.WinError(ct.get_last_error())
                assert wait(worker,0)==258
                verify_inherited_runtime(worker,ready["runtimeHandles"])
                assert permit_spent.read_bytes()==original_grant and permit_spent.stat().st_ino==grant_id
                assert not permit_ready.exists()
                if mode=="after-permit":
                    code=abort_signer(worker,guard)
                    assert_recovery_rejected("PERMIT_SPENT")
                    assert not intent.exists() and not mirror.exists() and not receipt.exists() and invocations(root)==0
                    assert not permit_ready.exists() and permit_spent.read_bytes()==original_grant
                    assert marker.read_bytes()==initial_provision and arb.read_bytes()==before_arb
                    return dict(mode=mode,signerExitCode=code,permitSpent=True,signingInvocations=0,retryAllowed=False)

                original_intent=intent.read_bytes()
                consumed_journal=journal.read_bytes()
                assert consumed_journal.startswith(initial_journal) and consumed_journal!=initial_journal
                assert mirror.read_bytes()==original_intent and marker.read_bytes()==initial_provision
                bundle=json.loads(original_intent)
                intent_doc=json.loads(base64.b64decode(bundle["intent"],validate=True))["body"]
                assert intent_doc["phase"]=="BEFORE_SIGN"
                assert independent_read()=={
                    "status":"SIGNING_OUTCOME_UNCERTAIN","authenticatedIntent":True,"authenticatedCustody":True,"externalAnchorVerified":True,
                    "hold":True,"retryAllowed":False,"releaseAllowed":False}
                assert (intent_doc["role"], intent_doc["batchSha256"])==("RQ",state["batch"])
                assert not receipt.exists()
                expected_calls=0 if mode in {"before-sign","after-journal"} else 1
                assert invocations(root)==expected_calls
                assert contender()=={"status":"BUSY","win32":32}
                if mode in {"held","recovery-missing-local-after-publication","journal-rollback-receipt-present"} or mode.startswith("total-loss-"):
                    guard.kill()
                    guard.wait(timeout=5)
                    assert wait(worker,0)==258 and contender()=={"status":"BUSY","win32":32}
                    verify_inherited_runtime(worker,ready["runtimeHandles"])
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
                    assert independent_read()=={"status":"RECEIPT_VERIFIED","authenticatedIntent":True,"authenticatedCustody":True,"externalAnchorVerified":True,
                        "hold":True,"retryAllowed":False,"releaseAllowed":False,
                        "receiptSha256":sha256(surviving).hexdigest()}
                    if mode=="journal-rollback-receipt-present":
                        journal.write_bytes(initial_journal)
                        assert_recovery_rejected("JOURNAL_INCONSISTENT")
                        assert receipt.read_bytes()==surviving and invocations(root)==1
                        assert journal.read_bytes()==initial_journal
                        return dict(mode=mode,verifiedReceiptPreserved=True,signingInvocations=1,retryAllowed=False)
                    if mode.startswith("total-loss-"):
                        intent.unlink()
                        mirror.unlink()
                        receipt.unlink()
                        phase="PERMIT_SPENT"
                        if mode=="total-loss-without-spent":
                            permit_spent.unlink()
                            phase="ANCHOR"
                        if mode=="total-loss-recreated-ready":
                            permit_spent.rename(external/"retained-original-permit.json")
                            with permit_ready.open("xb") as file:
                                file.write(original_grant)
                            assert permit_ready.stat().st_ino!=grant_id
                            phase="ANCHOR"
                        if mode in {"total-loss-restored-original-ready","total-loss-journal-torn"}:
                            permit_spent.rename(permit_ready)
                            assert permit_ready.stat().st_ino==grant_id and permit_ready.read_bytes()==original_grant
                            phase="JOURNAL_CONSUMED"
                            if mode=="total-loss-journal-torn":
                                consumed_journal=consumed_journal[:-1]
                                journal.write_bytes(consumed_journal)
                                phase="JOURNAL"
                        assert_recovery_rejected(phase)
                        assert journal.read_bytes()==consumed_journal
                        assert not intent.exists() and not receipt.exists() and not mirror.exists() and invocations(root)==1
                        assert marker.read_bytes()==initial_provision and arb.read_bytes()==before_arb
                        return dict(mode=mode,receiptPreviouslyPublished=True,bothCopiesAndReceiptAbsent=True,
                                    stopPhase=phase,signingInvocations=1,retryAllowed=False)
                    if mode=="recovery-missing-local-after-publication":
                        intent.unlink()
                        receipt.unlink()
                        for _ in range(2):
                            assert independent_read()==dict(status="EVIDENCE_REJECTED",phase="PRIMARY_MISSING",
                                authenticatedCustody=False,hold=True,retryAllowed=False,releaseAllowed=False)
                            assert contender()==dict(status="EVIDENCE_REJECTED",hold=True,retryAllowed=False)
                        assert not intent.exists() and not receipt.exists() and invocations(root)==1
                        assert mirror.read_bytes()==original_intent and marker.read_bytes()==initial_provision
                        assert arb.read_bytes()==before_arb and lock_identity(root)==identity
                        return dict(mode=mode,receiptPreviouslyPublished=True,primaryRecordsAbsent=True,
                                    anchorPreserved=True,signingInvocations=1,retryAllowed=False)
                    result=dict(mode=mode,guardKilled=True,signerKilled=False,
                                contenderDuringGuardLoss="BUSY",recovery="EXISTING",receiptPublished=True,
                                intentMatchesReceiptBody=True,runtimeAnchorsSurvivedGuardLoss=True)
                else:
                    exit_code=abort_signer(worker,guard)
                    assert lock_identity(root)==identity
                    if mode in {"recovery-missing-local-after-sign","recovery-missing-anchor","recovery-missing-provision"}:
                        if mode=="recovery-missing-local-after-sign":
                            intent.unlink()
                            phase="PRIMARY_MISSING"
                        elif mode=="recovery-missing-anchor":
                            mirror.unlink()
                            phase="ANCHOR_MISSING"
                        else:
                            marker.unlink()
                            phase="ANCHOR"
                        for _ in range(2):
                            assert independent_read()==dict(status="EVIDENCE_REJECTED",phase=phase,
                                authenticatedCustody=False,hold=True,retryAllowed=False,releaseAllowed=False)
                            assert contender()==dict(status="EVIDENCE_REJECTED",hold=True,retryAllowed=False)
                        assert invocations(root)==expected_calls and not receipt.exists() and arb.read_bytes()==before_arb
                        assert (mirror.read_bytes()==original_intent if mirror.exists() else phase=="ANCHOR_MISSING")
                        assert (intent.read_bytes()==original_intent if intent.exists() else phase=="PRIMARY_MISSING")
                        assert marker.exists()==(phase!="ANCHOR")
                        return dict(mode=mode,stopPhase=phase,signingInvocations=expected_calls,retryAllowed=False,
                                    signerExitCode=exit_code,receiptPublished=False)
                    if mode.startswith("recovery-"):
                        damaged = damage_bundle(mode,original_intent,root,node)
                        intent.write_bytes(damaged)
                        for _ in range(2):
                            assert independent_read()==dict(status="EVIDENCE_REJECTED",phase="CUSTODY",
                                authenticatedCustody=False,hold=True,retryAllowed=False,releaseAllowed=False)
                            assert contender()==dict(status="EVIDENCE_REJECTED",hold=True,retryAllowed=False)
                        assert invocations(root)==expected_calls and not receipt.exists()
                        assert intent.read_bytes()==damaged and arb.read_bytes()==before_arb
                        assert mirror.read_bytes()==original_intent and marker.read_bytes()==initial_provision
                        return dict(mode=mode,custodyRejected=True,evidencePreserved=True,receiptPublished=False,
                                    arbReceiptPreserved=True,signingInvocations=expected_calls,retryAllowed=False)
                    for _ in range(2):
                        assert contender()=={"status":"SIGNING_OUTCOME_UNCERTAIN","hold":True,"retryAllowed":False}
                    assert not receipt.exists()
                    assert independent_read()=={
                        "status":"SIGNING_OUTCOME_UNCERTAIN","authenticatedIntent":True,"authenticatedCustody":True,"externalAnchorVerified":True,
                        "hold":True,"retryAllowed":False,"releaseAllowed":False}
                    result=dict(mode=mode,guardKilled=False,signerKilled=True,
                                contenderDuringGuardLoss=None,recovery="SIGNING_OUTCOME_UNCERTAIN",
                                recoveryRepeatedWithoutSigning=True,receiptPublished=False,signerExitCode=exit_code)
                assert invocations(root)==expected_calls and intent.read_bytes()==original_intent
                assert journal.read_bytes()==consumed_journal
                assert mirror.read_bytes()==original_intent and marker.read_bytes()==initial_provision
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
    print(json.dumps({"schema":"BKL046_R18_R2_RQ_WITNESS_CUSTODY_AUTHORITY_FIXTURE_V10",
                      "cases":[exercise("held"),exercise("before-sign"),exercise("after-sign"),
                               exercise("wrong-witness-parent"),exercise("wrong-witness-lock"),
                               exercise("wrong-witness-decision"),exercise("wrong-witness-object"),
                               exercise("linked-witness-lock"),exercise("wrong-launch-created"),
                               exercise("wrong-launch-pid"),exercise("missing-launch"),
                               exercise("altered-launch-signature"),exercise("foreign-launch-key"),
                               exercise("wrong-launch-context"),exercise("recovery-replaced-launch"),
                               exercise("recovery-changed-intent"),exercise("recovery-truncated"),
                               exercise("recovery-missing-local-after-sign"),exercise("recovery-missing-local-after-publication"),
                               exercise("recovery-missing-anchor"),exercise("recovery-missing-provision"),
                               exercise("after-permit"),exercise("total-loss-with-spent"),
                               exercise("total-loss-without-spent"),exercise("total-loss-recreated-ready"),
                               exercise("after-journal"),exercise("total-loss-restored-original-ready"),
                               exercise("total-loss-journal-torn"),exercise("journal-rollback-receipt-present"),
                               exercise("worker-source-replacement")],
                      "role":"RQ","ephemeralKeysOnly":True,"productionQualified":False,
                      "canonicalRegistryAccessed":False,"admissionRequested":False,"pixInsightStarted":False},
                      sort_keys=True,indent=2))