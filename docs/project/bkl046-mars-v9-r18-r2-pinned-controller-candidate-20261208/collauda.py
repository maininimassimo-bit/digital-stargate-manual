"""Join the signed science-plan exchange to the actual R18 R2 replica lease."""
from base64 import b64decode,b64encode
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from uuid import uuid4

BRIDGE=Path("O:/BKL046-MARS-ZTF-V9-Orientation-Plan-Bridge-20261207")
CANDIDATE=Path("O:/BKL046-API-probe-R4-Soggetto-Comune-R18-R2-20261208/coordinator.py")
ORIENTATION=Path("O:/BKL046-MARS-ZTF-V9-R18-R2-Orientamento-Replica-20261208/riscontro-firmato.json")
PINS=dict(bridge="ee2792a831a099b284217baa3d0d9a1f354ae7805142e6010bf7cec02dcd4eea",
          guardian="d8ebb704adc6bcfe72adfcc856b8a12231abd24bbb8de81e67c815a6fe3776df",
          orientation="c2f9620378624b17bd2f21d295c5b96589715ee3d49036c80a0d5976933ad71f",
          python="c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d",
          node="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484")
INTERPRETER=["-I","-S","-B"]
OPERATION="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def pinned(path,want):
    raw=path.read_bytes()
    require(digest(raw)==want,f"PIN:{path.name}")
    return raw


def roots(state,work):
    base=Path(__file__).parent.resolve(strict=True)
    require(base.drive=="O:" and base.name.startswith("r18-mars-science-") and
            state.resolve(strict=True)==state and work.resolve(strict=True)==work and
            state.name=="state" and work.name=="work" and state.parent==work.parent and
            state.parent.parent==base,"ISOLATED_ROOTS")


def guardian(state,work):
    roots(state,work)
    path=Path(__file__).parent/"candidate.py"
    scope=dict(__name__="science_r18_replica",__file__=str(path))
    exec(compile(pinned(path,PINS["guardian"]),str(path),"exec"),scope)
    try:
        return scope["serve"]("BKL-046",OPERATION,state,scanner=lambda:[])
    except RuntimeError as err:
        if str(err)!="GUARDIAN_INPUT_LOST_OR_OVERSIZE":
            raise
        return 17


def parent(state,work):
    roots(state,work)
    from conferma import wire
    from consegna_piano import read_delivered_plan
    from ingresso_padre import bind_parent_handoff
    with bind_parent_handoff(sys.stdin.buffer,state=state,work_base=work) as (authority,admitted,root,claim):
        config=json.loads((root/"replica-dispatch.json").read_bytes())
        options=dict(config["options"])
        options.update(work=root,authority=authority,claim=claim,
                       layout_raw=b64decode(options["layout_raw"],validate=True))
        try:
            binding,verify,_=read_delivered_plan(**options)
            require(verify(binding) and authority.read()==admitted,"PARENT_BINDING")
            result=dict(verified=True,bindingSha256=digest(wire(binding)),nativeDispatch=False)
        except ValueError as err:
            result=dict(verified=False,reason=str(err),nativeDispatch=False)
        (root/"replica-parent-result.json").write_bytes(wire(result))
        sys.stdout.buffer.write(wire(result)+b"\n")
        sys.stdout.buffer.flush()
    return 0


@contextmanager
def bridge(node,launcher,issuer=False,claim_only=False):
    argv=[str(node),str(launcher/"ponte-stdio.cjs")]
    if issuer:
        argv.append("--issuer")
    elif claim_only:
        argv.append("--claim-only")
    p=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        yield p
    finally:
        p.stdin.close()
        require(p.wait(timeout=8)==0 and not p.stderr.read(),"BRIDGE_EXIT")


def scenario(stage,layout,layout_pin,case):
    from autorita_delegata import ControllerClaim,DelegatedAuthority
    from acquisizione_controllore import BRIDGE,PINS as BRIDGE_PINS,open_claim_controller
    from conferma import wire
    from consegna_piano import LEAF,publish_plan_envelope,read_delivered_plan
    import controllore_r4 as controller
    from emetti_piano import _bind_plan_vault,plan_binding
    from vault_dpapi import NODE,primitives

    case_root=stage/case
    case_root.mkdir()
    state,work,claims,journal=(case_root/name for name in ("state","work","claims","journal"))
    for directory in (state,work,claims,journal):
        directory.mkdir()
    fixture=json.loads(subprocess.run([str(NODE),str(stage/"test"/"materiale-testimone.cjs")],
        input=wire(dict(directory=str(claims))),
        capture_output=True,check=True,timeout=8).stdout)
    cfg=fixture["configuration"]
    require("validatedLaunchBindingSha256" not in cfg,"CLAIM_HAS_PLAN_PIN")
    public=json.loads(b64decode(cfg["trustRaw"],validate=True))["operator"]
    crypt,reality,_=primitives()
    token=reality()
    secret=bytearray(b64decode(fixture.pop("vaultKey"),validate=True))
    try:
        sealed=bytes(crypt(secret,True))
    finally:
        secret[:]=bytes(len(secret))

    def verify_token():
        require(reality()==token,"REPLICA_TOKEN")

    negative={}
    def reject(label, configuration, action=None, args=None, mode="--claim-only", reason=None):
        rows=[dict(sequence=1,action="configure",args=[configuration])]
        if action is not None:
            rows.append(dict(sequence=2,action=action,args=args))
        argv=[str(NODE),str(stage/"launcher"/"ponte-stdio.cjs")]
        if mode:
            argv.append(mode)
        trial=subprocess.run(argv,input=b"".join(wire(row)+b"\n" for row in rows),
                             capture_output=True,check=True,timeout=8)
        answers=[json.loads(line) for line in trial.stdout.splitlines()]
        require(not trial.stderr and len(answers)==len(rows) and "callback" not in answers[-1] and
                answers[-1]==dict(sequence=len(rows),ok=False,reason=reason),f"CLAIM_MODE:{label}:{answers}")
        require(not list(claims.iterdir()),"CLAIM_PREMATURE_WRITE")
        negative[label]=reason

    reject("prematurePlanPin",dict(cfg,validatedLaunchBindingSha256="0"*64),reason="ZTF_BRIDGE_FIELDS")
    reject("ordinaryWithoutPlanPin",cfg,mode=None,reason="ZTF_BRIDGE_FIELDS")
    reject("issuerWithoutPlanPin",cfg,mode="--issuer",reason="ZTF_BRIDGE_FIELDS")
    reject("changedTrustPin",dict(cfg,trustSha256="0"*64),reason="MARS_AUTH_TRUST_PIN")
    for action,arguments in (("joinClaim",[{},{}]),("start",[{},""]),("consumeStart",[{},{}]),
                             ("bindTranscript",[{}]),("close",[{},""]),("consumeClose",[{},{}]),
                             ("release",[{}]),("issuePlan",[{}]),("issue",[{}])):
        reject(action,cfg,action,arguments,reason="ZTF_BRIDGE_CLAIM_ONLY_ACTION")

    tracked=[]
    def spawn(*args,**kwargs):
        p=subprocess.Popen(*args,**kwargs)
        tracked.append(p)
        return p

    launcher=stage/"launcher"
    target=launcher/"lettore.cjs"
    original_bytes=target.read_bytes()
    target.write_bytes(original_bytes+b"\n// changed replica dependency\n")
    try:
        try:
            with open_claim_controller(cfg):
                raise AssertionError("ALTERED_DEPENDENCY_ACCEPTED")
        except ValueError as err:
            require(str(err)=="ZTF_CLAIM_RUNTIME_PIN","ALTERED_DEPENDENCY_REFUSAL")
    finally:
        target.write_bytes(original_bytes)
    require(not list(claims.iterdir()),"ALTERED_DEPENDENCY_CONSUMED_CLAIM")
    negative["changedTransitiveDependency"]="ZTF_CLAIM_RUNTIME_PIN"

    records={}
    reads=[]
    original_subprocess=controller.subprocess
    controller.subprocess=SimpleNamespace(Popen=spawn,PIPE=subprocess.PIPE,
                                          CREATE_NO_WINDOW=subprocess.CREATE_NO_WINDOW)
    try:
        import ctypes
        from fonte_r4 import kernel,INVALID
        def write_open_code(path):
            handle=kernel.CreateFileW(str(path),0x40000000,7,None,3,0x00200000,None)
            if handle==INVALID:
                return ctypes.get_last_error()
            kernel.CloseHandle(handle)
            return 0
        require(all(write_open_code(launcher/leaf)==0 for leaf in BRIDGE_PINS),"CLAIM_BASELINE_WRITE_OPEN")
        with open_claim_controller(cfg) as controller_claim:
            require(all(write_open_code(launcher/leaf)==32 for leaf in BRIDGE_PINS),"CLAIM_MODULE_CUSTODY")
            negative["writeWhileBridgeOpen"]="0x80070020"
            def dispatch(authority,handoff):
                admitted=authority.read()
                root=Path(handoff["workRoot"])
                claim=dict(action="ACQUIRE",claimSha256=handoff["claimSha256"],sessionNonce=handoff["sessionNonce"])
                args=dict(authority=authority,work=root,layout_raw=layout,layout_sha256=layout_pin)
                binding=plan_binding(**args,request="testimone-R18-R2",nonce=uuid4().hex)
                exact=dict(cfg,validatedLaunchBindingSha256=digest(wire(binding)))
                def vault_read():
                    reads.append(True)
                    return sealed
                signer=_bind_plan_vault(**args,claim=claim,read_sealed=vault_read,blob_sha256=digest(sealed),
                    operator_public=public,journal=journal,verify_token=verify_token)
                with bridge(NODE,launcher,issuer=True) as signer_pipe:
                    emitter=DelegatedAuthority(signer_pipe,exact,read_live=authority.read,original_window=None,
                        verify_exit=None,fetch_packet=None,invocation=None,plan_sign=signer)
                    require(emitter.join_claim(admitted["reservation"],claim),"SIGNER_CLAIM")
                    packet=emitter.issue_plan(binding)
                    require(emitter.shutdown(),"SIGNER_CLOSE")
                options=dict(**args,claim=claim,configuration=exact,request=binding["request"],nonce=binding["nonce"])
                publish_plan_envelope(envelope=packet,**options)
                checked,verify,_=read_delivered_plan(**options)
                require(checked==binding and verify(binding),"CONTROLLER_PLAN")
                request=dict(configuration=exact,request=binding["request"],nonce=binding["nonce"],
                             layout_raw=b64encode(layout).decode("ascii"),layout_sha256=layout_pin)
                (root/"replica-dispatch.json").write_bytes(wire(dict(options=request)))
                records.update(root=root,bindingSha256=digest(wire(binding)),reserve=admitted["reservation"],
                    statePins={name:digest((state/name).read_bytes()) for name in handoff["recordPins"]})
                if case=="changed":
                    path=root/LEAF
                    changed=json.loads(path.read_bytes())
                    path.write_bytes(wire(dict(changed,bindingSha256="0"*64)))
                    require(not verify(binding),"CONTROLLER_STALE_READBACK")
                return True

            argv=[sys.executable,*INTERPRETER,str(stage/Path(__file__).name)]
            try:
                controller.run_bound_attempt(guardian_argv=argv+["guardian",str(state),str(work)],
                    parent_argv=argv+["parent",str(state),str(work)],state=state,work_base=work,
                    authorize_acquire=controller_claim.acquire,bind_acquired_claim=controller_claim.bind,
                    preflight=lambda:True,seconds=15,dispatch_roles=dispatch)
            except ValueError as err:
                require(str(err)=="ZTF_R4_CONTROLLER_EXIT_EVIDENCE",f"EXPECTED_NO_RELEASE:{err}")
            else:
                raise AssertionError("RELEASE_UNEXPECTED")
    finally:
        controller.subprocess=original_subprocess
        for p in tracked:
            if p.stdin and not p.stdin.closed:
                p.stdin.close()
            try:
                p.wait(timeout=8)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait(timeout=8)
                raise
            errors=p.stderr.read()
            if errors:
                sys.stderr.buffer.write(errors)
    claim_bytes={item.name:digest(item.read_bytes()) for item in claims.iterdir()}
    require(len(claim_bytes)==2,"CLAIM_STORE_SCOPE")
    with bridge(NODE,launcher,claim_only=True) as input_only:
        reused=ControllerClaim(input_only,cfg)
        try:
            reused.acquire()
        except ValueError as err:
            require(str(err)=="MARS_CLAIM_ALREADY_CONSUMED","REPLAY_REFUSAL")
        else:
            raise AssertionError("CLAIM_REPLAYED")
    require(claim_bytes=={item.name:digest(item.read_bytes()) for item in claims.iterdir()},"REPLAY_CHANGED_CLAIM")
    negative["enrollmentReplay"]="MARS_CLAIM_ALREADY_CONSUMED"
    require(len(tracked)==2 and [p.returncode for p in tracked]==[17,0],"REPLICA_PROCESS_STATUS")
    require(len(reads)==1 and len(list(journal.glob("*-plan.json")))==1,"SINGLE_SIGNING")
    actual=json.loads((records["root"]/"replica-parent-result.json").read_bytes())
    expected=(dict(verified=True,bindingSha256=records["bindingSha256"],nativeDispatch=False) if case=="ordinary"
              else dict(verified=False,reason="ZTF_PLAN_DELIVERY_FRAME",nativeDispatch=False))
    require(actual==expected,"ORIGINAL_PARENT_RESULT")
    require(all(digest((state/name).read_bytes())==want for name,want in records["statePins"].items()) and
            not (state/f'{records["reserve"]}-released.json').exists(),"REPLICA_HELD")
    return dict(case=case,parentVerified=actual["verified"],rejection=actual.get("reason"),
                delegatedClaimBound=True,planVaultReads=len(reads),controllerReadbackVerified=True,
                preparedStateFilesPreserved=len(records["statePins"]),releaseReceipt=False,
                coordinatorAndParentExited=True,nativeDispatch=False,claimModeWithoutPlanPin=True,negative=negative)


def main(root,output):
    require(os.environ["COMPUTERNAME"].upper()=="DSG-SHARED" and root.drive=="O:" and
            root.resolve(strict=True)==root,"REPLICA_HOST")
    pinned(Path(sys.executable),PINS["python"])
    pinned(Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe"),PINS["node"])
    rows=json.loads(pinned(BRIDGE/"manifest.json",PINS["bridge"]))["files"]
    signed=json.loads(pinned(ORIENTATION,PINS["orientation"]))["signed"]
    report=signed["derivedLayout"]
    require(signed["releaseVerified"] and signed["retainedSignatureVerified"] and report["replicaOnly"],
            "ORIENTATION_SOURCE")
    layout=b64decode(report["rawLayout"],validate=True)
    require(digest(layout)==report["layoutSha256"],"LAYOUT_PIN")
    with tempfile.TemporaryDirectory(prefix="r18-mars-science-",dir=root) as place:
        stage=Path(place)
        require(stage.resolve().parent==root,"STAGING_SCOPE")
        for record in rows:
            rel=Path(record["file"])
            require(not rel.is_absolute() and ".." not in rel.parts,"SOURCE_PATH")
            if rel.parts[0] not in ("launcher","test"):
                continue
            raw=pinned(BRIDGE/rel,record["sha256"])
            require(len(raw)==record["bytes"],"SOURCE_SIZE")
            target=stage/rel
            target.parent.mkdir(exist_ok=True,parents=True)
            target.write_bytes(raw)
        bundle=Path(__file__).parent/"candidata"
        manifest=json.loads(pinned(bundle/"manifest-candidata.json",
                            "b48ea834efdd6a46a7ffe2d46f191c6a35cc084b4b9a10611c5b2c3cdfe4ce55"))
        for leaf in manifest["changed"]+manifest["added"]:
            row=next(row for row in manifest["files"] if row["file"]==leaf)
            (stage/leaf).write_bytes(pinned(bundle/leaf,row["sha256"]))
        (stage/"test"/"ponte-stdio.cjs").write_bytes((stage/"launcher"/"ponte-stdio.cjs").read_bytes())
        fixture=stage/"test"/"materiale-testimone.cjs"
        text=fixture.read_text(encoding="utf-8")
        item="    validatedLaunchBindingSha256:input.start.bindingSha256,\n"
        require(text.count(item)==1,"CLAIM_FIXTURE_PREIMAGE")
        fixture.write_text(text.replace(item,""),encoding="utf-8")
        (stage/"candidate.py").write_bytes(pinned(CANDIDATE,PINS["guardian"]))
        (stage/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
        sys.path.insert(0,str(stage/"launcher"))
        cases=[scenario(stage,layout,report["layoutSha256"],case) for case in ("ordinary","changed")]
    result=dict(schema="BKL046_MARS_R18_R2_PINNED_CONTROLLER_REPLICA_V1",pins=PINS,
                layoutSha256=report["layoutSha256"],cases=cases,canonicalRegistryAccessed=False,
                productionSigned=False,nativeAdmission=False,pixInsightStarted=False,scientificClosures=0)
    with output.open("x",encoding="utf-8") as writer:
        writer.write(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    if len(sys.argv)==4 and sys.argv[1] in ("guardian","parent"):
        sys.path.insert(0,str(Path(__file__).parent/"launcher"))
        raise SystemExit({"guardian":guardian,"parent":parent}[sys.argv[1]](*map(Path,sys.argv[2:])))
    main(*map(Path,sys.argv[1:]))