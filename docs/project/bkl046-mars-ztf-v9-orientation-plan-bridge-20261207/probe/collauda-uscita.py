"""Test the orientation-specific close and exact R4 release in an isolated register."""
from base64 import b64decode,b64encode
from hashlib import sha256
import ctypes as ct
from ctypes import wintypes as w
import json
from os import getpid
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from ammissione import LiveAdmission
from applicazione import ApplicationSupervisor,observe_spawn
from assembla import assemble
from chiudi_sonda import EXIT,FRAME,INTENT,PENDING,PERMIT,close_orientation
from evidenze_sonda import OrientationEvidence
from conferma import wire
from canale_osservatore_sonda import serve_observer
from collaudo_firma_live import bind_fixture,node,prepare_fixture
from vault_dpapi import NODE
from osserva_permesso import bind_live_probe_observer
from pipe_locale import LocalPipe
from controlla_sonda import _run,installation
from ingresso_padre import bind_parent_handoff
from finestra_nativa import describe
from fonte_r4 import ProcessWitness,ReadAuthority,identity,kernel
from ricevuta_orientamento import RESULT,endpoint_for
from rilascio import OrientationRelease,read_reply
from verifica import OPERATION,verify_observations
from orientamento_al_piano import POLICY,_derive_layout


def h(raw):
    return sha256(raw).hexdigest()


def source(witness):
    return dict(pid=witness.pid,creation=witness.creation,session=witness.session)


def parent(data=None):
    if data is None:
        data=json.loads(sys.stdin.buffer.readline())
    work,state=map(Path,(data["work"],data["state"]))
    scope,admitted,proof=(data[k] for k in ("scope","admitted","claim"))
    original=ProcessWitness(**data["original"])
    guardian=ProcessWitness(**data["guardian"])
    authority=ReadAuthority(state,directory_id=tuple(data["directoryId"]),reservation=scope["reservation"],
        original=original,guardian=guardian,caller_pid=data["controller"],record_pins=data["pins"],operation=OPERATION)
    assert authority.read()==admitted and original.pid==getpid()
    title="BKL046 orientation "+scope["reservation"][:8]
    app_process=subprocess.Popen([sys.executable,"-I","-S","-B",str(HERE/"testimone-qt.py"),
        "C:/Program Files/DSG-MARS-UI-v11/qt-runtime",str(work/"qt-fixture.png"),title,"ordinary"],
        stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    observer=None
    witness=observe_spawn(app_process)
    try:
        shown=read_reply(app_process.stdout,4)
        app=ApplicationSupervisor.__new__(ApplicationSupervisor)
        app.process,app._witness=app_process,witness
        facts=app.observe()
        window_class=describe(shown["hwnd"],facts["pid"])["windowClass"]
        observed=dict(data["fixture"],scope=scope,pid=facts["pid"])
        selected=verify_observations(observed,expected_scope=scope,expected_pid=facts["pid"],max_arcsec=.05)
        receipt=dict(schema="BKL046_ZTF_ORIENTATION_OBSERVATION_RECEIPT_V1",admission=admitted,
            pid=facts["pid"],creationFiletime=facts["creationFiletime"],scriptSha256=data["script"],
            rawObservations=observed,selected=selected)
        (work/RESULT).write_bytes(wire(receipt))
        observer=subprocess.Popen([sys.executable,"-I","-S","-B",str(Path(__file__)),"observer"],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        pinned_class=None if data["mode"]=="signed" else window_class
        observer_setup=dict(data,title=title,windowClass=pinned_class)
        if data["mode"] in {"signed","signedAltered","signedWindowAltered","signedPermitAltered"}:
            live=None
            try:
                with bind_fixture(observer_setup,observer,authority=authority,script_sha256=data["script"]) as (live,verifier):
                    def authorize_signed(request):
                        live.close_request=dict(request)
                        if data["mode"]=="signedAltered":
                            (work/FRAME).write_bytes((work/FRAME).read_bytes()+bytes([0]))
                        if data["mode"]=="signedWindowAltered":
                            pending=json.loads((work/PENDING).read_bytes())
                            pending["window"]["threadId"]+=1
                            (work/PENDING).write_bytes(wire(pending))
                        return verifier.authorize_close(request)

                    def release_signed(proof):
                        live.exit_proof=dict(proof)
                        return verifier.authorize_release(proof)

                    outcome=close_orientation(work=work,admitted=admitted,claim=proof,application=app,
                        read_live=authority.read,script_sha256=data["script"],max_arcsec=.05,title=title,
                        window_class=pinned_class,authorize_close=authorize_signed,consume_close=verifier.consume_close,
                        authorize_release=release_signed,read_release_permit=verifier.read_release_permit,seconds=4)
                    assert data["mode"] in {"signed","signedPermitAltered"} and app_process.poll()==0
                assert live.vault_reads==3
            except (OSError,ValueError):
                if data["mode"] not in {"signedAltered","signedWindowAltered"}:
                    raise
                refusal=read_reply(observer.stdout,5)
                assert refusal=={"signedEvidence":1,"reason":"ZTF_PROBE_EVIDENCE_REQUEST"}
                assert live.vault_reads==1 and app_process.poll() is None
                (work/"camera-fixture.json").write_bytes(wire(dict(reason=refusal["reason"],stillLive=True,
                    earlierStartVaultReads=live.vault_reads,closeVaultReads=0)))
                return
            assert read_reply(observer.stdout,5)=={"signedEvidence":3}
            if data["mode"]=="signedPermitAltered":
                (work/PERMIT).write_bytes((work/PERMIT).read_bytes()+bytes([0]))
            sys.stdout.buffer.write(wire(dict(outcome,vaultReads=live.vault_reads,observerEvidenceVerified=True,
                discoveredClassSigned=data["mode"]=="signed"))+bytes([10]))
            sys.stdout.buffer.flush()
            return

        observer.stdin.write(wire(observer_setup)+bytes([10]))
        observer.stdin.flush()
        decision_calls=[]

        def observe(action):
            observer.stdin.write(wire(dict(action=action))+bytes([10]))
            observer.stdin.flush()
            return read_reply(observer.stdout,4)

        def authorize(request):
            decision_calls.append(request.copy())
            if data["mode"]=="changedObservation":
                (work/RESULT).write_bytes(wire(dict(receipt,creationFiletime="1")))
            if data["mode"]=="denied":
                return None
            if data["mode"]=="changedObservation":
                return {"testScope":h(wire(request))}
            assert observe("close")==request
            if data["mode"]=="changedPendingFrame":
                (work/FRAME).write_bytes(b"fixture substitution")
            return {"testScope":h(wire(request))}

        def consume(result,request):
            assert decision_calls==[request]
            return result=={"testScope":h(wire(request))}

        def release(request):
            assert observe("release")==request
            return dict(action="RELEASE_ORIENTATION_PROBE",reservation=scope["reservation"],
                claimSha256=proof["claimSha256"],observationSha256=request["observationSha256"])

        try:
            outcome=close_orientation(work=work,admitted=admitted,claim=proof,application=app,
                read_live=authority.read,script_sha256=data["script"],max_arcsec=.05,title=title,window_class=window_class,
                authorize_close=authorize,consume_close=consume,authorize_release=release,seconds=4)
        except ValueError as exc:
            (work/"camera-fixture.json").write_bytes(wire(dict(reason=str(exc),stillLive=app_process.poll() is None)))
            return
        assert app_process.poll()==0
        if data["mode"]=="changedFrame":
            (work/"orientation-original-window.png").write_bytes(b"fixture substitution")
        sys.stdout.buffer.write(wire(outcome)+bytes([10]))
        sys.stdout.buffer.flush()
    finally:
        if observer is not None:
            observer.stdin.close()
            assert observer.wait(timeout=5)==0 and not observer.stderr.read()
        if app_process.poll() is None:
            app_process.terminate()
        app_process.wait(timeout=5)
        witness.close()
        original.close()
        guardian.close()


def test(root,fixture,mode):
    state=root/("record-"+mode)/"state"
    state.mkdir(parents=True)
    guard=subprocess.Popen([sys.executable,"-I","-S","-B",str(HERE/"guardiano-replica.py"),str(state),"ordinary",str(root/"coordinator-pinned.py")],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    guardian=observe_spawn(guard)
    scientific=original=None
    try:
        ready=read_reply(guard.stdout,5)
        assert ready["status"]=="LEASE_READY"
        reservation=ready["reservation"]
        work=root/reservation
        work.mkdir()
        scientific=subprocess.Popen([sys.executable,"-I","-S","-B",str(Path(__file__)),"parent"],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        original=observe_spawn(scientific)
        guard.stdin.write(wire(dict(command="BIND_ORIGINAL",pid=original.pid,
            creationFiletime=str(original.creation)))+bytes([10]))
        guard.stdin.flush()
        assert read_reply(guard.stdout,5)["status"]=="ORIGINAL_BOUND"
        files=("active.json",f"{reservation}-acquired.json",f"{reservation}-original.json")
        pins={name:h((state/name).read_bytes()) for name in files}
        directory=identity(state,directory=True)
        authority=ReadAuthority(state,directory_id=directory,reservation=reservation,original=original,
            guardian=guardian,caller_pid=getpid(),record_pins=pins,operation=OPERATION)
        admitted=authority.read()
        scope=dict(operation=OPERATION,reservation=reservation,session=original.session,request="testimone",
                   subjectSha256="a"*64)
        nonce=uuid4().hex
        live=LiveAdmission(scope=scope,admission=admitted,nonce=nonce,endpoints=[endpoint_for(nonce)],
            seconds=15,operation=OPERATION)
        _,script=assemble(scope=scope,nonce=nonce,live_pin=live.launch_pin(),
            native_profile=dict(reservation=reservation,slot=221,configDirectory="C:/fixture"))
        claim=dict(action="ACQUIRE",claimSha256="d"*64,sessionNonce=uuid4().hex)
        signer=None
        if mode in {"signed","signedAltered","signedWindowAltered","signedPermitAltered"}:
            claim_root=root/(mode+"-claim")
            claim_root.mkdir()
            signer=prepare_fixture(claim_root,admitted)
            claim=signer["claim"]
        release=OrientationRelease(state=state,authority=authority,guardian=guard,parent=scientific,witness=original,
            claim_sha256=claim["claimSha256"],require_permit=signer is not None)
        handoff=dict(state=state.as_posix(),work=work.as_posix(),admitted=admitted,scope=scope,claim=claim,
            original=source(original),guardian=source(guardian),controller=getpid(),pins=pins,directoryId=list(directory),
            mode=mode,fixture=fixture,script=script,signer=signer)
        scientific.stdin.write(wire(handoff)+bytes([10]))
        scientific.stdin.close()
        scientific.stdin=None
        stdout,stderr=scientific.communicate(timeout=14)
        assert scientific.returncode==0 and not stderr,(scientific.returncode,stderr.decode())
        reason=None
        verified=False
        report={}
        if mode in {"signedAltered","signedWindowAltered"}:
            fault=json.loads((work/"camera-fixture.json").read_bytes())
            reason="ZTF_PROBE_EVIDENCE_REQUEST"
            assert fault==dict(reason=reason,stillLive=True,earlierStartVaultReads=1,closeVaultReads=0) and not stdout
            assert not (work/INTENT).exists()
            report["vaultReads"]=fault["earlierStartVaultReads"]
            report["closeVaultReads"]=fault["closeVaultReads"]
        elif mode in {"denied","changedObservation","changedPendingFrame"}:
            fault=json.loads((work/"camera-fixture.json").read_bytes())
            reason={"denied":"ZTF_ORIENTATION_CLOSE_PERMISSION","changedObservation":"ZTF_ORIENTATION_CLOSE_DRIFT","changedPendingFrame":"ZTF_ORIENTATION_CLOSE_PUBLICATION_DRIFT"}[mode]
            assert fault==dict(reason=reason,stillLive=True) and not stdout
            assert not (work/INTENT).exists()
        else:
            report=json.loads(stdout)
            assert report["originalExitVerified"] is True
            try:
                released=release.commit(work/EXIT,report["evidenceSha256"])
                assert released["activeAbsent"] and released["originalRecordsVerified"]
                verified=True
            except ValueError as exc:
                reason=str(exc)
            if mode=="signed":
                packet=json.loads((work/PERMIT).read_bytes())
                trust=json.loads(b64decode(signer["config"]["trustRaw"],validate=True))
                verify=("const c=require('node:crypto'),fs=require('node:fs');"
                    "const x=JSON.parse(fs.readFileSync(0,'utf8'));"
                    "const k=c.createPublicKey({key:Buffer.from(x.operator,'base64'),format:'der',type:'spki'});"
                    "process.exit(c.verify(null,Buffer.from(x.body,'base64'),k,Buffer.from(x.sig,'base64'))?0:1);")
                output=subprocess.run([str(NODE),"-e",verify],input=wire(dict(operator=trust["operator"],
                    body=b64encode(wire(packet["body"])).decode("ascii"),sig=packet["signature"])),
                    timeout=5,capture_output=True,check=True)
                assert not output.stdout and not output.stderr
                report["retainedSignatureVerified"]=True
                scope_pin=scope["subjectSha256"]
                policy=dict(schema=POLICY,reservation=reservation,orientationSubjectSha256=scope_pin,
                    grantSha256=signer["ownerSha256"],sessionNonce=claim["sessionNonce"],
                    operatorSpki=trust["operator"],operatorSpkiSha256=h(b64decode(trust["operator"],validate=True)),
                    maxArcsec=.05,profileSlot=222)
                raw=wire(policy)
                layout,evidence=_derive_layout(work=work,state=state,policy_raw=raw,policy_sha256=h(raw))
                assert h(layout)==evidence["layoutSha256"] and evidence["r4ReleaseSha256"]==released["releaseSha256"]
                expected=json.loads((work/RESULT).read_bytes())["selected"]
                assert json.loads(layout)["orientation"]=={key:dict(transform=row["transform"],
                    pixelCenterOffset=row["pixelCenterOffset"],maxArcsec=.05) for key,row in expected.items()}
                assert _derive_layout(work=work,state=state,policy_raw=raw,policy_sha256=h(raw))==(layout,evidence)
                rejected={}
                def reject(label,policy_raw,pin,reason):
                    try:
                        _derive_layout(work=work,state=state,policy_raw=policy_raw,policy_sha256=pin)
                    except ValueError as exc:
                        assert str(exc)==reason,(label,str(exc))
                        rejected[label]=str(exc)
                    else:
                        raise AssertionError(label)
                reject("changedPolicy",raw,"0"*64,"ZTF_HANDOFF_POLICY_PIN")
                altered=wire(dict(policy,operatorSpki=trust["deployment"],
                    operatorSpkiSha256=h(b64decode(trust["deployment"],validate=True))))
                reject("wrongSigner",altered,h(altered),"ZTF_HANDOFF_SIGNATURE")
                altered=wire(dict(policy,orientationSubjectSha256="b"*64))
                reject("wrongSubject",altered,h(altered),"ZTF_HANDOFF_SCIENCE_SCOPE")
                altered=wire(dict(policy,sessionNonce="0"*32))
                reject("wrongEnrollment",altered,h(altered),"ZTF_HANDOFF_SIGNER_SCOPE")
                r4_release=state/f"{reservation}-released.json"
                r4_raw=r4_release.read_bytes()
                r4_release.write_bytes(wire(dict(json.loads(r4_raw),parentExitCode=1)))
                try:
                    reject("changedR4Receipt",raw,h(raw),"ZTF_HANDOFF_R4_RECEIPT")
                finally:
                    r4_release.write_bytes(r4_raw)
                report["derivedLayout"]=dict(evidence,rejected=rejected,replicaOnly=True,
                    rawLayout=b64encode(layout).decode("ascii"))
            if mode in {"ordinary","signed"}:
                assert verified and reason is None,(verified,reason)
            else:
                expected={"signedPermitAltered":"ZTF_ORIENTATION_RELEASE_PERMIT_PIN","changedFrame":"ZTF_ORIENTATION_RELEASE_FRAME"}
                assert reason==expected[mode],reason
        assert (state/"active.json").exists()!=verified
        assert bool(list(state.glob("*-released.json")))==verified
        return dict(case=mode,reason=reason,releaseVerified=verified,exitEvidence=(work/EXIT).is_file(),
                    closeIntent=(work/INTENT).is_file(),operatorVaultReads=report.get("vaultReads",0),
                    observerSignedLive=report.get("observerEvidenceVerified",False),
                    closeVaultReads=report.get("closeVaultReads"),
                    discoveredClassSigned=report.get("discoveredClassSigned",False),
                    retainedSignatureVerified=report.get("retainedSignatureVerified",False),
                    derivedLayout=report.get("derivedLayout"))
    finally:
        if guard.stdin and not guard.stdin.closed:
            guard.stdin.close()
        assert guard.wait(timeout=5) in (0,1) and not guard.stderr.read()
        guardian.close()
        if original is not None:
            original.close()


def dispatched_parent():
    state,base=map(Path,sys.argv[2:4])
    with bind_parent_handoff(sys.stdin.buffer,state=state,work_base=base) as (authority,admitted,work,claim):
        config=json.loads((work/"fixture-dispatch.json").read_bytes())
        payload=dict(config,work=work.as_posix(),state=state.as_posix(),admitted=admitted,claim=claim,
            original=source(authority.original),guardian=source(authority.guardian),controller=authority.caller_pid,
            pins=authority.record_pins,directoryId=list(authority.directory_id))
        parent(payload)


def combined_controller(root,fixture):
    state=root/"combined"/"state"
    base=root/"combined-work"
    state.mkdir(parents=True)
    base.mkdir()
    argv=[sys.executable,"-I","-S","-B"]
    assert installation(sys.executable)[-3:]==[OPERATION,"--guardian","--identity-v2"]
    claim=dict(action="ACQUIRE",claimSha256="e"*64,sessionNonce=uuid4().hex)
    class FixtureClaim:
        def acquire(self):
            return dict(claim)
        def bind(self,authority,received):
            return received==claim and authority.read()["operation"]==OPERATION

    def dispatch(authority,handoff):
        admitted=authority.read()
        work=Path(handoff["workRoot"])
        scope=dict(operation=OPERATION,reservation=admitted["reservation"],session=admitted["session"],
            request="testimone-integrato",subjectSha256="a"*64)
        nonce=uuid4().hex
        live=LiveAdmission(scope=scope,admission=admitted,nonce=nonce,endpoints=[endpoint_for(nonce)],
            seconds=15,operation=OPERATION)
        _,script=assemble(scope=scope,nonce=nonce,live_pin=live.launch_pin(),
            native_profile=dict(reservation=scope["reservation"],slot=221,configDirectory="C:/fixture"))
        (work/"fixture-dispatch.json").write_bytes(wire(dict(mode="ordinary",scope=scope,fixture=fixture,script=script)))
        return True

    released=_run(guardian_argv=argv+[str(HERE/"guardiano-replica.py"),str(state),"ordinary",str(root/"coordinator-pinned.py")],
        parent_argv=argv+[str(Path(__file__)),"dispatched",str(state),str(base)],state=state,work_base=base,
        controller_claim=FixtureClaim(),dispatch=dispatch,preflight=lambda:True,seconds=15)
    assert released["activeAbsent"] and released["originalRecordsVerified"]
    return dict(released=True,exactController=True,scopedParentEntry=True,
                receiptSha256=released["releaseSha256"])

def observer_process():
    data=json.loads(sys.stdin.buffer.readline())
    original=ProcessWitness(**data["original"])
    guardian=ProcessWitness(**data["guardian"])
    try:
        authority=ReadAuthority(Path(data["state"]),directory_id=tuple(data["directoryId"]),
            reservation=data["scope"]["reservation"],original=original,guardian=guardian,
            caller_pid=data["controller"],record_pins=data["pins"],operation=OPERATION)
        def verify_fixture_image(witness):
            query=kernel.QueryFullProcessImageNameW
            query.argtypes=(w.HANDLE,w.DWORD,w.LPWSTR,ct.POINTER(w.DWORD))
            query.restype=w.BOOL
            expected=Path(sys.executable)
            name=ct.create_unicode_buffer(32768)
            length=w.DWORD(len(name))
            return bool(query(witness.handle,0,name,ct.byref(length))) and Path(name.value)==expected

        with OrientationEvidence(work=data["work"],admitted=data["admitted"],claim=data["claim"],
                read_live=authority.read,verify_image=verify_fixture_image,
                script_sha256=data["script"],max_arcsec=.05,title=data["title"],
                window_class=data["windowClass"]) as evidence:
            if data["mode"] in {"signed","signedAltered","signedWindowAltered","signedPermitAltered"}:
                signed_observer(data,authority,evidence)
                return
            for line in sys.stdin.buffer:
                action=json.loads(line)["action"]
                read={"close":evidence.read_close,"release":evidence.read_release}[action]
                result=read()
                assert read()==result
                sys.stdout.buffer.write(wire(result)+bytes([10]))
                sys.stdout.buffer.flush()
    finally:
        original.close()
        guardian.close()


def signed_observer(data,authority,evidence):
    calls=[]
    with node(HERE/"osservatore-fixture.cjs") as key:
        public=read_reply(key.stdout,5)

        def sign(body):
            key.stdin.write(wire({"body":b64encode(body).decode("ascii")})+bytes([10]))
            key.stdin.flush()
            result=b64decode(key.stdout.readline().strip(),validate=True)
            calls.append(True)
            return result

        reader=bind_live_probe_observer(evidence=evidence,read_start=lambda:data["testStart"],sign=sign)
        reason=None
        issuer=ProcessWitness(**data["observerExpectedIssuer"])
        try:
            with LocalPipe(data["pipeAddress"]) as pipe:
                pipe.begin_accept()
                print(json.dumps(public),flush=True)
                try:
                    serve_observer(pipe,issuer=issuer,check=lambda:authority.read()==data["admitted"],
                                   observe=reader,seconds=20)
                except ValueError as exc:
                    if data["mode"] not in {"signedAltered","signedWindowAltered"}:
                        raise
                    reason=str(exc)
        finally:
            issuer.close()
        result={"signedEvidence":len(calls)}
        if reason is not None:
            result["reason"]=reason
        print(json.dumps(result),flush=True)


if len(sys.argv)==2 and sys.argv[1]=="observer":
    observer_process()
elif len(sys.argv)==2 and sys.argv[1]=="parent":
    parent()
elif len(sys.argv)>1 and sys.argv[1]=="dispatched":
    dispatched_parent()
else:
    with tempfile.TemporaryDirectory(prefix="orientation-exit-",dir=HERE) as name:
        work=Path(name)
        coordinator=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py").read_bytes()
        assert h(coordinator)=="d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
        (work/"coordinator-pinned.py").write_bytes(coordinator)
        fixture=work/"fixture.json"
        made=subprocess.run([sys.executable,"-I","-S","-B",str(HERE/"collauda.py"),sys.argv[1],str(fixture)],
            capture_output=True,check=True,timeout=15)
        assert not made.stderr
        cases=[test(work,json.loads(fixture.read_bytes()),mode)
            for mode in ("signed","signedAltered","signedWindowAltered","signedPermitAltered","ordinary","denied","changedObservation","changedPendingFrame","changedFrame")]
        combined=combined_controller(work,json.loads(fixture.read_bytes()))
    print(json.dumps(dict(cases=cases,combined=combined,actualR4GuardianReplica=True,realQtWindow=True,
        fixtureClosePermission=True,independentObserverProcess=True,independentIssuerProcess=True,distinctNamedPipes=True,trueNativeProbe=False,canonicalRegistryWritten=False,
        pixInsightStarted=False,nativeAdmission=False)))
