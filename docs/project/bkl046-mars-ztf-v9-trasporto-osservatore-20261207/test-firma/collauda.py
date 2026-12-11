"""Exercise the named pipe, issuer, observation, DPAPI, and verifier in one lab."""
from base64 import b64decode,b64encode
import csv
import os
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from contextlib import ExitStack
from types import SimpleNamespace
import sys
import tempfile
from time import monotonic,sleep
from uuid import uuid4

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from autorita_delegata import DelegatedAuthority
from conferma import wire,OPERATION,PIPE_PREFIX
from emetti_osservazione import bind_interactive_observer
from pipe_osservatore import ObserverChannel,endpoint_for,run_observer
from fonte_r4 import ProcessWitness,kernel
from pipe_firmatario import scoped_listener,PermitChannel,serve_permits,permit_endpoint,production_channel
from transazione_vault import _bind_transaction,serve_scientific_signer
from vault_dpapi import NODE,NODE_PIN,_bind_vault,primitives

def h(raw):
    return sha256(raw).hexdigest()


def material(root):
    root.mkdir()
    reservation=str(uuid4())
    from ingresso_padre import local_facts
    session=local_facts()["session"]
    admission=dict(operation=OPERATION,reservation=reservation,session=session,originalParentPid=100,
                   activeSha256="a"*64,originalSha256="b"*64)
    scope=dict(operation=OPERATION,reservation=reservation,session=session,request="testimone",
        nonce=uuid4().hex,slot=1,bindingSha256="c"*64,descriptorSha256=h((HERE/"descrittore.json").read_bytes()))
    invocation="test-M20"
    original=dict(pid=101,creationFiletime="134400010000000000",session=session)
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
    secret=bytearray(b64decode(data.pop("vaultKey"),validate=True))
    return dict(configuration=data["configuration"],scope=scope,admission=admission,start=start,close=close,
        invocation=invocation,transcript=transcript.decode("ascii"),original=original,observed=observed,
        exitProof=expected_exit),secret


def facts(pid,handle):
    clocks=[w.FILETIME() for _ in range(4)]
    session=w.DWORD()
    assert kernel.GetProcessTimes(int(handle),*(ct.byref(it) for it in clocks))
    assert kernel.ProcessIdToSessionId(pid,ct.byref(session))
    return dict(pid=pid,session=session.value,creation=clocks[0].dwHighDateTime<<32|clocks[0].dwLowDateTime)


def stop(process):
    if process.stdin and not process.stdin.closed:
        process.stdin.close()
    try:
        process.wait(timeout=4)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=4)


def client(node):
    data=json.loads(sys.stdin.buffer.readline())
    scope=data["admission"]
    witness=ProcessWitness(**data["peer"])
    peer=subprocess.Popen([node,str(HERE/"ponte-stdio.cjs")],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        if data["mode"]=="clientParentDrift":
            scope=dict(scope,originalParentPid=scope["originalParentPid"]+1)
        if data["mode"]=="wrongServiceSession":
            production_channel(witness,scope=scope,claim=data["claim"],read_live=lambda:scope)
            raise AssertionError("Fixture process accepted as Session 0 signer")
        with PermitChannel(data["endpoint"],server=witness,scope=scope,read_live=lambda:scope) as pipe:
            authority=DelegatedAuthority(peer,data["configuration"],read_live=lambda:scope,
                original_window=lambda hwnd:data["observed"],verify_exit=lambda proof:proof==data["exitProof"],
                fetch_packet=pipe.request,invocation=data["invocation"])
            assert authority.join_claim(scope['reservation'],data['claim'])
            start=dict(data["start"])
            if data["mode"]=="foreignArgv":
                start["argvSha256"]="0"*64
            authority.bind_prepared_start(lambda:dict(start))
            proof=authority.authorize_start(start)
            assert authority.consume_start(proof,start)
            if data["mode"]=="delayedClose":
                sleep(5.5)
            authority.bind_terminal_source(lambda:data["transcript"].encode("ascii"),lambda:data["original"])
            proof=authority.authorize_close(data["close"])
            assert authority.consume_close(proof,data["close"])
            decision=authority.authorize_release(data["exitProof"])
            assert authority.shutdown()
            print(json.dumps(dict(received=True,releaseAuthorized=decision["action"]=="RELEASE")))
    except (ValueError,OSError) as exc:
        print(json.dumps(dict(received=False,error=str(exc))))
    finally:
        witness.close()
        stop(peer)


def observer_process(node):
    crypto=subprocess.Popen([node,str(HERE/"osservatore-testimone.cjs")],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    witnesses=[]
    evidence_reads=[]
    observer_signatures=[]
    try:
        trust=json.loads(crypto.stdout.readline())
        trust.pop("fixtureSecret")
        print(json.dumps(trust),flush=True)
        data=json.loads(sys.stdin.buffer.readline())
        own=ProcessWitness(**data["own"])
        witnesses.append(own)
        signer=ProcessWitness(**data["signer"])
        witnesses.append(signer)
        scope=data["scope"]
        signed_scope=data["signedScope"]
        mode=data["mode"]

        def evidence(name):
            action=data[name]["action"]
            evidence_reads.append(action)
            row=dict(data[name])
            if mode=="observerStartDrift" and name=="start":
                row["startupScriptSha256"]="0"*64
            if mode=="observerCloseDrift" and name=="close" and observer_signatures==["START_NATIVE","CLOSE_NATURAL"]:
                row["terminalSha256"]="0"*64
            return row

        def sign_observation(raw):
            observer_signatures.append(json.loads(b64decode(json.loads(raw)["pendingPermit"],validate=True))["action"])
            crypto.stdin.write(b64encode(raw)+b"\n")
            crypto.stdin.flush()
            return b64decode(crypto.stdout.readline().strip(),validate=True)

        interactive=bind_interactive_observer(scope=signed_scope,read_live=lambda:scope,
            read_start=lambda:evidence("start"),read_close=lambda:evidence("close"),sign=sign_observation)
        try:
            count=run_observer(scope=scope,claim=data["claim"],own=own,signer=signer,observe=interactive,
                read_live=lambda:scope,run_seconds=16)
            refused=None
        except (ValueError,OSError) as exc:
            count=None
            refused=str(exc)
        print(json.dumps(dict(count=count,refused=refused,evidenceReads=evidence_reads,
            observerSignatures=observer_signatures)),flush=True)
    finally:
        for witness in witnesses:
            witness.close()
        stop(crypto)


def check(mode,root):
    data,ephemeral=material(root)
    crypt,reality,_=primitives()
    token=reality()
    try:
        sealed=bytes(crypt(ephemeral,True))
    finally:
        ephemeral[:]=bytes(len(ephemeral))
    expected=data["admission"]
    public=json.loads(b64decode(data["configuration"]["trustRaw"],validate=True))["operator"]
    reads=[]
    calls=[]
    def read_blob():
        reads.append(True)
        return sealed

    process=subprocess.Popen([str(NODE),str(HERE/"ponte-stdio.cjs"),"--issuer"],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    client_peer=original=None
    production_boundary=None
    observer=subprocess.Popen([sys.executable,"-I","-S","-B",str(Path(__file__)),str(NODE),"observer"],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        client_peer=subprocess.Popen([sys.executable,"-I","-S","-B",str(Path(__file__)),
            str(NODE),"client"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        original=ProcessWitness(**facts(client_peer.pid,client_peer._handle))
        expected.update(originalParentPid=original.pid,session=original.session)
        assert expected["session"]==data["start"]["session"]
        signed_grant=json.loads(b64decode(data["configuration"]["ownerRaw"],validate=True))["body"]
        signed_scope={**expected,"sessionNonce":signed_grant["sessionNonce"],
            "operatorGrantSha256":h(b64decode(data["configuration"]["ownerRaw"],validate=True))}
        trust=json.loads(observer.stdout.readline())
        observer_channel=None
        def observe(raw):
            calls.append(json.loads(raw)["action"])
            return observer_channel.request(raw)
        def verify_token():
            assert reality()==token
        def factory(reader):
            return _bind_vault(node=NODE,node_sha256=NODE_PIN,blob_sha256=h(sealed),operator_public=public,
                read_sealed=read_blob,read_authorized=reader,verify_token=verify_token)
        vault=_bind_transaction(scope=signed_scope,observer_public=trust["observerPublic"],
            observer_sha256=trust["observerSha256"],operator_public=public,read_live=lambda:expected,
            request_observation=observe,make_vault=factory)

        service=DelegatedAuthority(process,data["configuration"],read_live=lambda:expected,
            original_window=lambda hwnd:data["observed"],verify_exit=lambda proof:False,
            fetch_packet=None,invocation=data["invocation"],vault_sign=vault)
        def with_verifier(live,action):
            peer=subprocess.Popen([str(NODE),str(HERE/"ponte-stdio.cjs")],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            try:
                verifier=DelegatedAuthority(peer,data["configuration"],read_live=lambda:live,
                    original_window=None,verify_exit=None,fetch_packet=None,invocation=None)
                result=action(verifier)
                assert verifier.shutdown()
                return result
            finally:
                stop(peer)

        negative=[]
        def reject(live,action,expected_error):
            try:
                with_verifier(live,action)
            except ValueError as exc:
                assert str(exc)==expected_error,(str(exc),expected_error)
            else:
                raise AssertionError(expected_error)
            negative.append(expected_error)
        controller_process=subprocess.Popen([str(NODE),str(HERE/"ponte-stdio.cjs")],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            controller=DelegatedAuthority(controller_process,data["configuration"],read_live=lambda:expected,
                original_window=None,verify_exit=None,fetch_packet=None,invocation=None)
            data["claim"]=controller.acquire()
            if mode=="ordinary":
                reject(expected,lambda v:v.join_claim(expected["reservation"],data["claim"]),"MARS_CLAIM_MISSING")
            assert controller.bind_claim(expected["reservation"])
            assert controller.shutdown()
        finally:
            stop(controller_process)
        if mode=="ordinary":
            reject(expected,lambda v:v.acquire(),"MARS_CLAIM_ALREADY_CONSUMED")
            wrong=dict(expected,reservation="4925ea43-f6b4-4a2d-bfb8-247e0c668d5b")
            reject(wrong,lambda v:v.join_claim(wrong["reservation"],data["claim"]),"MARS_CLAIM_READBACK")
            shifted=dict(expected,originalParentPid=expected["originalParentPid"]+1)
            reject(shifted,lambda v:v.join_claim(shifted["reservation"],data["claim"]),"MARS_CLAIM_READBACK")
            reject(expected,lambda v:v.join_claim(expected["reservation"],dict(data["claim"],claimSha256="0"*64)),
                   "MARS_CLAIM_PROOF_SCOPE")
        folder=Path(data["configuration"]["claimDirectory"])
        unique_records={path.name:h(path.read_bytes()) for path in folder.glob("*.json")}
        assert len(unique_records)==2
        assert service.join_claim(expected["reservation"],data["claim"])
        service.bind_prepared_start(lambda:data["start"])
        service.bind_terminal_source(lambda:data["transcript"].encode("ascii"),lambda:data["original"])
        path=permit_endpoint(expected,data["claim"])
        assert path==permit_endpoint(expected,data["claim"])
        assert path!=permit_endpoint(expected,dict(data["claim"],claimSha256="0"*64))
        assert path!=permit_endpoint(dict(expected,originalSha256="0"*64),data["claim"])
        utility=Path(os.environ["SystemRoot"])/"System32"/"whoami.exe"
        checked=subprocess.run([str(utility),"/user","/fo","csv","/nh"],capture_output=True,check=True)
        sid=list(csv.reader(checked.stdout.decode("ascii").splitlines()))[0][1]
        kernel.GetCurrentProcess.restype=w.HANDLE
        started=monotonic()
        with ExitStack() as stack:
            observer_facts=facts(observer.pid,observer._handle)
            observer_witness=ProcessWitness(**observer_facts)
            stack.callback(observer_witness.close)
            signer_facts=facts(os.getpid(),kernel.GetCurrentProcess())
            listen_observer=stack.enter_context(scoped_listener(endpoint_for(expected,data["claim"],observer_witness),
                service_sid=sid,client_sid=sid))
            listen_observer.begin_accept()
            presented_signer=dict(signer_facts)
            if mode=="untrustedSignerProcess":
                presented_signer=facts(process.pid,process._handle)
            observer.stdin.write(wire(dict(own=observer_facts,signer=presented_signer,scope=expected,
                signedScope=signed_scope,claim=data["claim"],start=data["start"],close=data["close"],mode=mode))+b"\n")
            observer.stdin.close()
            observer.stdin=None
            listen_observer.accept(5)
            retained=observer_witness
            if mode=="untrustedObserverProcess":
                retained=ProcessWitness(**facts(process.pid,process._handle))
                stack.callback(retained.close)
            observer_channel=ObserverChannel(listen_observer,observer=retained,scope=expected,
                claim=data["claim"],read_live=lambda:expected,run_seconds=16)
            if mode=="ordinary":
                class Disallowed:
                    def __getattribute__(self,name):
                        raise AssertionError("Unexpected dependency hit "+name)
                    def __call__(self,*args,**kwargs):
                        raise AssertionError("Unexpected callback hit")
                absent=Disallowed()
                try:
                    serve_scientific_signer(authority=SimpleNamespace(read=lambda:expected),claim=data["claim"],
                        protected_scope=signed_scope,observer=observer_witness,observer_public=trust["observerPublic"],
                        observer_sha256=trust["observerSha256"],operator_public=public,blob_sha256=h(sealed),
                        read_sealed=absent,issuer_process=absent,configuration=data["configuration"],
                        prepared_start=absent,read_transcript=absent,observe_original=absent,observe_window=absent,
                        invocation=data["invocation"],service_sid=sid,observer_sid=sid,client_sid=sid,
                        observer_ready=absent,permit_ready=absent,run_seconds=1)
                except ValueError as exc:
                    production_boundary=str(exc)
                    assert production_boundary=="ZTF_VAULT_RESTRICTED_SESSION"
                else:
                    raise AssertionError("Service started under interactive account")
            listener=stack.enter_context(scoped_listener(path,service_sid=sid,client_sid=sid))
            listener.begin_accept()
            client_peer.stdin.write(wire(dict(data,mode=mode,endpoint=path,peer=signer_facts))+b"\n")
            client_peer.stdin.close()
            client_peer.stdin=None
            result=None
            if mode not in {"clientParentDrift","wrongServiceSession"}:
                listener.accept(5)
                presented=original
                if mode=="serverParentDrift":
                    presented=ProcessWitness(**signer_facts)
                try:
                    result=serve_permits(listener,client=presented,scope=expected,
                        read_live=lambda:expected,emit=service.issue,run_seconds=14)
                except (ValueError,OSError) as exc:
                    result=str(exc)
                finally:
                    if presented is not original:
                        presented.close()
        observation,observation_err=observer.communicate(timeout=6)
        assert not observation_err and observer.returncode==0,(observation,observation_err)
        info=json.loads(observation)
        evidence_reads=info["evidenceReads"]
        observer_signatures=info["observerSignatures"]
        out,err=client_peer.communicate(timeout=6)
        assert not err and client_peer.returncode==0,(err,client_peer.returncode)
        got=json.loads(out)
        if mode in {"ordinary","delayedClose"}:
            assert result==2 and got==dict(received=True,releaseAuthorized=True), (result,got)
            assert len(reads)==2 and calls==["START_NATIVE","CLOSE_NATURAL"]
            assert info["count"]==2
            assert service.shutdown()
        else:
            assert got["received"] is False,(result,got)
            if mode not in {"observerStartDrift","observerCloseDrift","untrustedSignerProcess","untrustedObserverProcess"}:
                assert reads==calls==[],(result,got)
            if mode=="observerStartDrift":
                assert result=="ZTF_OBSERVER_ISSUE_EVIDENCE" and reads==observer_signatures==[]
            if mode=="observerCloseDrift":
                assert result=="ZTF_OBSERVER_ISSUE_EVIDENCE" and len(reads)==1 and observer_signatures==["START_NATIVE","CLOSE_NATURAL"]
            if mode=="untrustedObserverProcess":
                assert result=="ZTF_OBSERVER_PIPE_PEER" and reads==observer_signatures==[]
            if mode=="untrustedSignerProcess":
                assert info["refused"]=="ZTF_OBSERVER_PIPE_PEER" and reads==observer_signatures==[]
            if mode=="foreignArgv":
                assert result=="MARS_AUTH_START_SCOPE",(result,got)
            if mode=="serverParentDrift":
                assert result=="ZTF_SIGNER_PIPE_PARENT",(result,got)
            if mode=="clientParentDrift":
                assert got["error"]=="ZTF_SIGNER_PIPE_PARENT",(result,got)
            if mode=="wrongServiceSession":
                assert got["error"]=="ZTF_SIGNER_PIPE_SERVICE_SESSION",(result,got)
            if result is None:
                result=got["error"]
        assert {path.name:h(path.read_bytes()) for path in folder.glob("*.json")}==unique_records
        return dict(case=mode,issuerResult=result,vaultReads=len(reads),observationCalls=calls,
                    uniqueClaimRecords=len(unique_records),unchangedClaimRecords=True,negativeClaimCases=negative,
                    evidenceReads=evidence_reads,observerSignatures=observer_signatures,
                    observerPid=observer.pid,signerPid=os.getpid(),productionBoundary=production_boundary,verifierReleaseDecision=got.get("releaseAuthorized",False),elapsedSeconds=round(monotonic()-started,3))
    finally:
        if original is not None:
            original.close()
        if client_peer is not None:
            stop(client_peer)
        stop(observer)
        stop(process)


if len(sys.argv)>2:
    (client if sys.argv[2]=="client" else observer_process)(sys.argv[1])
else:
    with tempfile.TemporaryDirectory(prefix="lab-integrato-",dir=HERE) as name:
        cases=[check(mode,Path(name)/mode) for mode in ("ordinary","delayedClose","foreignArgv","serverParentDrift","clientParentDrift","wrongServiceSession","observerStartDrift","observerCloseDrift","untrustedSignerProcess","untrustedObserverProcess")]
    print(json.dumps(dict(cases=cases,actualLocalNamedPipe=True,independentNodeProcesses=True,observerViaSeparatePythonProcess=True,
        dpapiCurrentUser=True,fixtureEd25519=True,productionServiceStarted=False,
        pixInsightStarted=False,nativeAdmission=False)))
