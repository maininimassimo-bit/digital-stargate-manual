"""Run a test window, signed close and exit evidence under the real R4 replica."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE.parent/"launcher"))
sys.path.insert(0,str(HERE))
from autorita_delegata import DelegatedAuthority
from finestra_nativa import describe
from materiale_osservatore import bind_closure_observation
from identita_nativa import LEAF,bind_original_reader,publish_original,verify_original
from applicazione import ApplicationSupervisor,observe_spawn
from chiusura_padre import close_from_parent
from conferma import wire
from ingresso_padre import bind_parent_handoff
from rilascio import write_exit_evidence
from trascrizione_testimone import transcript

registry,base=map(Path,sys.argv[1:3])
node,mode=sys.argv[3:5]
with bind_parent_handoff(sys.stdin.buffer,state=registry,work_base=base) as (authority,admitted,root,claim):
    reservation=admitted["reservation"]
    config,bridge=map(Path,sys.argv[5:7])
    verifier=subprocess.Popen([node,str(bridge)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        verify=DelegatedAuthority(verifier,json.loads(config.read_bytes()),read_live=authority.read,
            original_window=None,verify_exit=None,fetch_packet=None,invocation=None)
        assert verify.join_claim(reservation,claim) and verify.shutdown()
    finally:
        verifier.stdin.close()
        assert verifier.wait(timeout=5)==0
    title="DSG MARS/ZTF testimone "+reservation[:8]
    process=subprocess.Popen([sys.executable,"-I","-S","-B",str(HERE/"testimone.py"),
        "C:/Program Files/DSG-MARS-UI-v11/qt-runtime",str(root/"frame-lab.png"),title,"ordinary"],
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    observed=observe_spawn(process)
    signer=None
    try:
        shown=json.loads(process.stdout.readline())
        assert shown["pid"]==process.pid and authority.read()==admitted
        app=ApplicationSupervisor.__new__(ApplicationSupervisor)
        app.process=process
        app._witness=observed
        original=app.observe()
        image=Path(sys.executable)
        image_hash=sha256(image.read_bytes()).hexdigest()
        try:
            verify_original(original,authority.guardian,image)
        except ValueError as exc:
            assert str(exc)=="ZTF_NATIVE_ORIGINAL_ANCESTRY",str(exc)
        else:
            raise AssertionError("Wrong creator process accepted")
        publish_original(root,authority,original,executable=image,image_sha256=image_hash)
        read_original=bind_original_reader(root,authority,executable=image,image_sha256=image_hash)
        assert read_original()==original
        scope=dict(operation=admitted["operation"],reservation=reservation,request="testimone-r4",
            nonce=uuid4().hex,session=observed.session,bindingSha256="c"*64,
            descriptorSha256=sha256((HERE/"descrittore.json").read_bytes()).hexdigest(),slot=1)
        raw=transcript(scope,{**original,"pid":original["pid"]+(mode=="foreignPid")},
                       "fixture-M20",mode)

        (root/"m20-terminal-transcript.json").write_bytes(raw)
        reader=bind_closure_observation(work=root,admitted=admitted,scope=scope,read_live=authority.read,
            original=original,node=node,invocation="fixture-M20",title=title,
            window_class="foreign-window-class" if mode=="observerWindowDrift" else describe(shown["hwnd"],original["pid"])["windowClass"])
        class Terminal:
            def read_transcript(self):
                assert authority.read()==admitted
                return raw

        signer=subprocess.Popen([node,str(HERE/"autorita-testimone.cjs"),str(HERE/"testimone.py")],
                    stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)

        def ask(command,**kwargs):
            signer.stdin.write(json.dumps(dict(command=command,**kwargs))+"\n")
            signer.stdin.flush()
            received=json.loads(signer.stdout.readline())
            if received["reason"] is not None:
                raise ValueError(received["reason"])
            return received["result"]

        def authorize(request):
            if mode=="observerOriginalDrift":
                recorded=json.loads((root/LEAF).read_bytes())
                recorded["original"]["pid"]=authority.guardian.pid
                (root/LEAF).write_bytes(wire(recorded))
            assert read_original()==original
            assert reader()==request
            (root/"observer-proof-lab.json").write_bytes(wire({"independentReadback":True,
                "originalProcessIdentity":True,"wrongParentRefused":True}))
            decoded=json.loads(raw)
            h=lambda value:sha256(value.encode("ascii")).hexdigest()
            terminal={**scope,"receiptSha256":h(decoded["receipt"]),
                "readbackVerified":True,"receiptReadSha256":h(decoded["readback"]),
                "continuationStartSha256":h(decoded["continuation"]),
                "outcome":"NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW"}
            assert ask("init",request=request,identity={**original,"hwnd":shown["hwnd"],
                "originalHandleVerified":True},terminal=terminal) is True
            return ask("authorize",request=request,deny=False)

        def consume(permission,request):
            return ask("consume",permission=permission,request=request)

        def issue_release(proof):
            actual=app.verify_exit()
            assert actual["exitCode"]==0 and actual["pid"]==proof["pid"] and \
                str(actual["creationFiletime"])==proof["creationFiletime"]
            decision=ask("release",proof=proof,exitVerified=True)
            assert decision["action"]=="RELEASE" and decision["reservation"]==reservation
            # This lab signs the GUI permit separately from the controller's enrollment.
            return dict(decision,claimSha256="0"*64 if mode=="foreignReleaseClaim" else claim["claimSha256"])

        # The independent test terminal is synthetic. The process, captured frame and exit are real.
        try:
            outcome=close_from_parent(root=root,scope=scope,invocation="fixture-M20",application=app,
                terminal=Terminal(),node=node,read_live=authority.read,admitted=admitted,
                title=title,expected_class=None,authorize=authorize,consume=consume,exit_seconds=4)
        except ValueError as exc:
            with (root/"esito-negativo-lab.json").open("xb") as failure:
                failure.write(wire(dict(reason=str(exc),originalStillLive=process.poll() is None)))
            raise
        assert process.poll()==0 and outcome["frameSha256"]!=sha256((root/"frame-lab.png").read_bytes()).hexdigest()
        pin=write_exit_evidence(root/"exit-release-evidence.json",admitted=admitted,proof=outcome,
            authorize_release=issue_release)
        sys.stdout.buffer.write(wire(dict(evidenceSha256=pin,originalExitVerified=True))+b"\n")
        sys.stdout.buffer.flush()
    finally:
        if signer is not None:
            signer.stdin.close()
            signer.stdin=None
            error=signer.communicate(timeout=4)[1]
            assert not error and signer.returncode==0
        if process.poll() is None:
            # Only the isolated witness is ever cleaned up in a negative fixture.
            process.terminate()
        process.wait(timeout=5)
        observed.close()
