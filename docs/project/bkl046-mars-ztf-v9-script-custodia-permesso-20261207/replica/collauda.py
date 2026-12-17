from ctypes import WinDLL, WinError, POINTER, byref, get_last_error, wintypes
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types

ROOT=Path(sys.argv[1])
INSTALL=Path(sys.argv[2])
HERE=Path(__file__).parent
OPERATION="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
R4_PIN="d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
LEGACY_GUARDIAN_PIN="7e30b71581360e5f8be26db89d039ceda0d415e0f63d02810aa8f96b7dd9a263"
CHAIN_PIN="431ebddc25a955e1245d4d9a64e2194a6d688945f49ba1e702e504476f31fa03"
TERMINAL_PINS={'terminale.py': '38838a4ddcf29314aeb2a58a51643e26fc25af0492e24e89c346619b9936f1ec', 'terminale.js': '020b72e3aef7b49d8b58feef54b2a729f3c46547a2adc9d87685f453fa552da2', 'client.cjs': '6c9c02a085084c9db8c9ad256a1f2e9408ae3634d27cece48f2ac97661bae4a6'}
LEGACY="BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001"


def sha(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    if sha(raw)!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def exact_child_handle(process):
    kernel=WinDLL("kernel32",use_last_error=True)
    query=kernel.GetProcessTimes
    query.argtypes=(wintypes.HANDLE,*([POINTER(wintypes.FILETIME)]*4))
    query.restype=wintypes.BOOL
    times=[wintypes.FILETIME() for _ in range(4)]
    if not query(wintypes.HANDLE(int(process._handle)),*(byref(x) for x in times)):
        raise WinError(get_last_error())
    return str((times[0].dwHighDateTime<<32)|times[0].dwLowDateTime)


def guard_program(registry):
    if (not registry.is_absolute() or registry.parent.parent!=HERE or
            not registry.parent.name.startswith("ztf-r4-replica-") or registry.name!="isolated-state"
            or registry.exists()):
        raise ValueError("Isolated R4 registry required")
    installed=INSTALL/"coordinator.py"
    raw=read(installed,R4_PIN)
    module=types.ModuleType("installed_r4_only_for_replica")
    module.__file__=str(installed)
    sys.modules[module.__name__]=module
    exec(compile(raw,str(installed),"exec"),module.__dict__)
    # This fixture has no PixInsight process. The production inventory is not called.
    return module.serve("BKL-046",OPERATION,state=registry,scanner=lambda:[])


def load_chain(args,binding,reservation):
    raw=read(HERE/"catena.py",CHAIN_PIN)
    old=b'BKL046-MARS-ZTF-ingressi-codificati-20261204'
    if raw.count(old)!=1:
        raise ValueError("Pinned fixture input seam differs")
    raw=raw.replace(old,old+b'-r2')
    peer_anchor=b'                    bound_reader=json.loads(child.stdout)'
    if raw.count(peer_anchor)!=1:
        raise ValueError("Pinned peer observation seam differs")
    raw=raw.replace(peer_anchor,peer_anchor+b'\n                    observed_terminal["peer"] = {"pid": proc.pid, "creation": str(filetime)}')
    seam=b'return (active==binding and get_peer'
    if raw.count(seam)!=1:
        raise ValueError("Integrated chain admission seam differs")
    raw=raw.replace(seam,b'return (replica_admission() is True and active==binding and get_peer')
    seam_root=b'root=Path(temporary)/str(uuid4())'
    if raw.count(seam_root)!=1:
        raise ValueError("Integrated chain reservation seam differs")
    raw=raw.replace(seam_root,b'root=Path(temporary)/replica_reservation')
    module=types.ModuleType("ztf_integrated_chain")
    module.FIXTURE_FILES=HERE
    module.TERMINAL_CLIENT_PINS={key:TERMINAL_PINS[key] for key in ("terminale.js","client.cjs")}
    module.terminal_exchange={"__name__":"m20_terminal_exchange"}
    exec(compile(read(HERE/"terminale.py",TERMINAL_PINS["terminale.py"]),"m20-terminal","exec"),
         module.terminal_exchange)
    observed = {}
    class ObservedExchange(module.terminal_exchange["TerminalExchange"]):
        def run(self):
            outcome = super().run()
            if self.transcript is not None:
                observed["transcript"] = self.transcript.decode("ascii")
            return outcome
    module.terminal_exchange["TerminalExchange"] = ObservedExchange
    module.observed_terminal = observed
    module.replica_admission=binding
    module.replica_reservation=reservation
    previous=sys.argv
    try:
        # The chain fixture uses an isolated scope and never launches PixInsight.
        sys.argv=[previous[0],*(str(item) for item in args)]
        exec(compile(raw,"pinned-ztf-chain","exec"),module.__dict__)
    finally:
        sys.argv=previous
    import_pinned = module.import_pinned
    def read_fixture_source(name, args):
        value = import_pinned(name, args)
        if name == "xisf":
            value["ROOT"] = Path("U:/coordinatore-r4-bkl046")
        return value
    module.import_pinned = read_fixture_source
    return module


def scientific_parent(mode,work,chain_args):
    grant=json.loads(sys.stdin.buffer.readline())
    registry=work/"isolated-state"
    if work.parent!=HERE or not work.name.startswith("ztf-r4-replica-") or grant["reservation"]!=str(
            __import__("uuid").UUID(grant["reservation"])):
        raise ValueError("Scientific fixture scope differs")
    record=lambda suffix:(registry/(grant["reservation"]+"-"+suffix+".json")).read_bytes()
    acquired,original=record("acquired"),record("original")
    if (sha(acquired)!=grant["acquiredSha256"] or sha(original)!=grant["originalSha256"]
            or json.loads(acquired)["operation"]!=OPERATION or json.loads(original)["pid"]!=os.getpid()
            or str(json.loads(original)["creationFiletime"])!=grant["parentFiletime"]
            or json.loads(original)["callerPid"]!=os.getppid()):
        raise ValueError("Original parent does not match isolated records")

    kernel=WinDLL("kernel32",use_last_error=True)
    kernel.OpenProcess.argtypes=(wintypes.DWORD,wintypes.BOOL,wintypes.DWORD)
    kernel.OpenProcess.restype=wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes=(wintypes.HANDLE,wintypes.DWORD)
    kernel.WaitForSingleObject.restype=wintypes.DWORD
    kernel.CloseHandle.argtypes=(wintypes.HANDLE,)
    guardian=kernel.OpenProcess(0x00100000,False,json.loads(acquired)["coordinatorPid"])
    if not guardian:
        raise WinError(get_last_error())

    def live():
        return (kernel.WaitForSingleObject(guardian,0)==258 and (registry/"active.json").read_bytes()==acquired
                and record("acquired")==acquired and record("original")==original
                and not (registry/(grant["reservation"]+"-released.json")).exists())

    try:
        if not live():
            raise ValueError("Replica unavailable before chain")
        r4_source={"__name__":"read_only_r4_source"}
        source=HERE/"fonte_r4.py"
        exec(compile(read(source,"51b1742f1382f90c47a7674d79b35ea1391c90c955ff0d91223e3cb126871f08"),str(source),"exec"),r4_source)
        session=wintypes.DWORD()
        if not r4_source["kernel"].ProcessIdToSessionId(os.getpid(),byref(session)) or session.value==0:
            raise ValueError("Original fixture session not proven")
        Parent=r4_source["ProcessWitness"]
        original_process=Parent(os.getpid(),int(grant["parentFiletime"]),session.value)
        guardian_process=None
        try:
            guardian_process=Parent(json.loads(acquired)["coordinatorPid"],int(grant["guardianCreationFiletime"]),session.value)
            record_pins={"active.json":sha(acquired),grant["reservation"]+"-acquired.json":sha(acquired),
                         grant["reservation"]+"-original.json":sha(original)}
            agreement=r4_source["ReadAuthority"](registry,directory_id=r4_source["identity"](registry,directory=True),
                reservation=grant["reservation"],original=original_process,guardian=guardian_process,
                caller_pid=os.getppid(),record_pins=record_pins)
            agreement.read()
        except BaseException:
            original_process.close()
            if guardian_process is not None:
                guardian_process.close()
            raise
        def admitted():
            return live() and agreement.read()["reservation"]==grant["reservation"]
        chain=load_chain(chain_args,admitted,grant["reservation"])
        def records(session):
            if not live():
                raise ValueError("Replica unavailable during authorization test")
            row=agreement.read()
            if row["session"]!=session:
                raise ValueError("Replica session differs")
            return row
        chain.replica_records=records
        # Execute one nominated case with the actual isolated reservation on the peer frames.
        def selected(mode_arg,clients,deps,inputs):
            return run(mode_arg,clients,deps,inputs) if mode_arg==mode else None
        run=chain.run
        chain.run=selected
        namespace={"__name__":"input_custody_fixture"}
        resolver_source=HERE/"verifica-ingressi.py"
        exec(compile(read(resolver_source,"7c8a2245f7b6ad37e18de4c107c98c478fc1aa2df7169aa4dd56d4b819415f6c"),str(resolver_source),"exec"),namespace)
        chain.input_identity=Parent
        chain.input_exited=lambda witness:r4_source["kernel"].WaitForSingleObject(witness.handle,0)==0
        def execute(custody,plan,prepared,script_permit):
            chain.prepare_launch_permit=script_permit
            chain.prepared_handoff=prepared
            chain.resolved_plan=plan
            chain.input_custody=custody
            return chain.main()["cases"][mode]
        actual,plan_report=namespace["run"](agreement,chain_args[1],admitted,HERE/"custodia-ingressi.py",execute)
        scenarios={"__name__":"read_only_r4_faults"}
        source=HERE/"prova_fonte.py"
        exec(compile(read(source,"1ad5fafe5868c898d34ff72ebe5215071a8913ed9b3a100b0940b419f60815df"),str(source),"exec"),scenarios)
        actual["readerDirectNegative"]=scenarios["verify_mutations"](
            r4_source,root=work,admission=agreement,acquired=acquired,original_raw=original) if mode=="ok" else 0
        if not live():
            raise ValueError("Replica changed before scientific parent exit")
        actual["transcriptForReplicaReview"] = chain.observed_terminal.get("transcript") if actual["reader"] else None
        actual["peerForReplicaReview"] = chain.observed_terminal.get("peer") if actual["reader"] else None
        actual["planResolver"]=plan_report
        print(json.dumps(actual,sort_keys=True),flush=True)
        return 17 if grant.get("fixtureExit17") else 0
    finally:
        if "original_process" in locals():
            original_process.close()
        if "guardian_process" in locals() and guardian_process is not None:
            guardian_process.close()
        kernel.CloseHandle(guardian)


def main(chain_args,guardian_source):
    raw=read(guardian_source,LEGACY_GUARDIAN_PIN)
    if raw.count(LEGACY.encode("ascii"))!=1:
        raise ValueError("Prior guardian operation differs")
    scope={"__name__":"local_witness_guardian","__file__":str(guardian_source)}
    exec(compile(raw.replace(LEGACY.encode("ascii"),OPERATION.encode("ascii")),"prior-local-guardian","exec"),scope)
    canonical=INSTALL/"state/active.json"
    def snapshot():
        try:
            return canonical.read_bytes()
        except FileNotFoundError:
            return None
    original=snapshot()
    if original is not None:
        raise ValueError("Replica requires inactive canonical registry")
    answers={}
    script=str(Path(__file__))
    envargs=[sys.executable,"-I","-S","-B",script,str(ROOT),str(INSTALL)]
    for case,mode,exit17 in (("normal","ok",False),):
        with tempfile.TemporaryDirectory(prefix="ztf-r4-replica-",dir=HERE) as name:
            work=Path(name)
            registry=work/"isolated-state"
            guardian_proc=subprocess.Popen([*envargs,"--guardian",str(registry)],stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                guard=scope["Guardian"](guardian_proc,registry)
                proc=subprocess.Popen([*envargs,"--parent",mode,str(work),*(str(value) for value in chain_args)],
                    stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
                try:
                    filetime=exact_child_handle(proc)
                    grant=guard.bind({"pid":proc.pid,"creationFiletime":filetime})
                    grant.update(parentFiletime=filetime,fixtureExit17=exit17,guardianCreationFiletime=exact_child_handle(guardian_proc))
                    data,errors=proc.communicate(json.dumps(grant).encode("ascii")+b"\n",timeout=240)
                    expected_exit=17 if exit17 else 0
                    if proc.returncode!=expected_exit:
                        raise ValueError(f"Fixture parent exit: {proc.returncode} {errors.decode(errors='replace')}")
                    result=json.loads(data)
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.communicate(timeout=5)
                guard.guard()
                if case=="normal" and result["verifiedSpfcArtifacts"]!=["calibratedImage","before","after"]:
                    raise ValueError("SPFC custody incomplete")
                if case=="orionSpfcMissing" and (result["m20GrantSent"] or result["verifiedSpfcArtifacts"]):
                    raise ValueError("Continuation after missing Orion SPFC evidence")
                if case=="m20SpfcMissing" and (not result["m20GrantSent"] or result["verifiedSpfcArtifacts"]!=["calibratedImage"]):
                    raise ValueError("M20 false-evidence control did not reach scope")
                verified=result["reader"]
                if verified is not None and (verified.get("boundRealTranscript") is not True or
                        verified.get("readbackVerified") is not True or verified.get("negativeCases")!=9 or
                        verified.get("signedBindingSha256")!=result["planResolver"]["signedBindingSha256"] or
                        verified.get("startupScriptSha256")!=result["startupScriptSha256"] or
                        verified.get("foreignPlanPermitsRefused") is not True or
                        verified.get("signedClosePermitsConsumed")!=1 or verified.get("unverifiedExitFenced") is not True or
                        verified.get("descriptorSha256")!="3ff4d09d4eccf9226f5fbd16fc0810e10f0d8a1a9f037fe354cff17cf2b960f7" or
                        verified.get("previousDescriptorCloseRefused") is not True):
                    raise ValueError("Reader report differs")
                permitted=(proc.returncode==0 and result["terminal"]=="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW"
                           and verified is not None)
                if permitted!=(case=="normal"):
                    raise ValueError("Unexpected release decision")
                if permitted:
                    guard.release(proc.returncode,work)
                elif (registry/(guard.reservation+"-released.json")).exists():
                    raise ValueError("Refused case has release evidence")
                helper = HERE / "review_replica.py"
                namespace = {"__file__": str(helper), "__name__": "replica_review"}
                exec(compile(helper.read_bytes(), str(helper), "exec"), namespace)
                run_case = namespace["run_case"]
                assessment = run_case(result["transcriptForReplicaReview"], reservation=guard.reservation,
                    actual_pid=(result["peerForReplicaReview"] or {}).get("pid"),
                    actual_creation=(result["peerForReplicaReview"] or {}).get("creation"), reader_verified=verified is not None,
                    exit_code=proc.returncode, release_verified=permitted,
                    signed_binding_sha256=result["planResolver"]["signedBindingSha256"])
                expected_review = ("NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW" if case == "normal" else
                                   "INCONCLUSIVE_NATIVE_CUSTODY_INCOMPLETE" if case == "nonZeroExit" else
                                   "INCONCLUSIVE_NO_NATIVE_RECEIPT")
                if assessment["result"] != expected_review:
                    raise ValueError("Unexpected replica review outcome: " + case)
                answers[case]={"terminal":result["terminal"],"exitCode":proc.returncode,"offlineReview":assessment,
                               "releaseReceiptVerified":permitted,"replicaReservationRetained":not permitted,
                               "readerVerified":verified is not None,
                               "signedFixturePermitConsumed":verified is not None,
                               "readerNegativeCases":verified["negativeCases"] if verified is not None else 0,
                               "readerV9DescriptorSha256":verified["descriptorSha256"] if verified is not None else None,
                               "terminalSignedBindingSha256":verified["signedBindingSha256"] if verified is not None else None,
                               "foreignPlanPermitsRefused":verified is not None and verified["foreignPlanPermitsRefused"],
                               "previousDescriptorCloseRefused":verified is not None and verified["previousDescriptorCloseRefused"],
                               "readerDirectNegative":result["readerDirectNegative"],
                               "verifiedSpfcArtifacts":result["verifiedSpfcArtifacts"],"verifiedSpectralExports":result["verifiedSpectralExports"],"planResolver":result["planResolver"],"nativeInputExitBound":result["nativeInputExitBound"],
                               "startupScriptSha256":result["startupScriptSha256"],"handoffSameOriginalConfirmed":result["handoffSameOriginalConfirmed"],"m20ConsentSent":result["m20GrantSent"]}
            finally:
                if guardian_proc.stdin:
                    guardian_proc.stdin.close()
                if guardian_proc.poll() is None:
                    try:
                        guardian_proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        guardian_proc.kill()
                        guardian_proc.wait(timeout=5)
        if snapshot()!=original:
            raise ValueError("Canonical record changed independently during fixture")
    return dict(schema="BKL046_MARS_ZTF_R4_REPLICA_RELEASE_FIXTURE_V1",cases=answers,
                installedCoordinatorSha256=R4_PIN,pinnedIntegratedChain=CHAIN_PIN,
                fixtureInventorySimulated=True,actualOriginalParentExit=True,replicaReservationBoundToPipe=True,guardianHandleObserved=True,canonicalStateIdentical=True,
                actualTerminalFramingAndReadback=True,originalR4ReadProviderUsed=True,
                canonicalInitiallyInactive=True,nativeExecutions=0,canonicalAdmissionRequested=False,scientificClosures=0)


if __name__=="__main__":
    action=sys.argv[3]
    if action=="--guardian":
        raise SystemExit(guard_program(Path(sys.argv[4])))
    if action=="--parent":
        raise SystemExit(scientific_parent(sys.argv[4],Path(sys.argv[5]),list(map(Path,sys.argv[6:]))))
    if action!="--test":
        raise ValueError("Unknown fixture entry point")
    print(json.dumps(main(list(map(Path,sys.argv[5:])),Path(sys.argv[4])),indent=2,sort_keys=True))