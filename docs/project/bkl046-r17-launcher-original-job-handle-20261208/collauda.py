"""Witness exact candidate process, held identity, provider and exit FILETIME."""
import ast
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import types

ROOT=Path(__file__).resolve().parent
SCRATCH=Path(r"O:\dsg-shared-runtime-v3")


def candidate(name):
    file=ROOT/"candidato"/(name+".py")
    module=types.ModuleType("candidate."+name)
    sys.modules[module.__name__]=module
    exec(compile(file.read_bytes(),str(file),"exec"),module.__dict__)
    return module


def empty(*args):
    return None


def forbidden(callback,label):
    try:
        callback()
    except (RuntimeError, ValueError) as error:
        assert label in str(error),(label,str(error))
    else:
        raise AssertionError("Expected refusal: "+label)


class ReadLocks:
    def __init__(self,rows,*,guard,progress_guard):
        assert rows==[]
        self.verify=guard


def primitive_type(binding, process_type):
    original=(ROOT/"fonti/native_held_process.py").read_bytes()
    assert sha256(original).hexdigest()=="4ec60b1fc2203624871a0492d6b88dc74090cec4735d722e8d46df7146b3462c"
    # Run the actual declared delta from the source binding instead of a copy.
    raw=(ROOT/"candidato/primitive_binding.py").read_bytes()
    tree=ast.parse(raw)
    edit=next(node for node in ast.walk(tree) if isinstance(node,ast.If) and
              ast.unparse(node.test)=="name == 'HeldNativeProcess'")
    old,new=(statement.value.value for statement in edit.body[:2])
    ns=dict(__name__="replica_held",require=binding.need,ctypes=ctypes,os=os,OriginalJobProcess=process_type)
    source=original.decode("utf8")
    fields={node.name:ast.get_source_segment(source,node) for node in ast.parse(source).body
            if isinstance(node,ast.ClassDef)}
    assert fields["HeldNativeProcess"].count(old)==1
    fields["HeldNativeProcess"]=fields["HeldNativeProcess"].replace(old,new,1)
    for value in fields.values():
        exec(compile(value,"<held candidate body>","exec"),ns)
    return ns["HeldNativeProcess"]


def run(root,mode,api,owned,held_type,provider_module,session_module,exit_module):
    scope=dict(operationRef="a"*32,sessionNonce="b"*32,planSha256="c"*64,implementationSha256="d"*64)
    job=api.new_job()
    duplicate=api.bind("DuplicateHandle",api.w.BOOL,api.w.HANDLE,api.w.HANDLE,api.w.HANDLE,
                       ctypes.POINTER(api.w.HANDLE),api.w.DWORD,api.w.BOOL,api.w.DWORD)
    current=api.bind("GetCurrentProcess",api.w.HANDLE)
    wait=api.bind("WaitForSingleObject",api.w.DWORD,api.w.HANDLE,api.w.DWORD)
    temporary=api.w.HANDLE()
    api.checked(duplicate(current(),job,current(),ctypes.byref(temporary),5,False,0))
    revoked=False
    calls=[]
    def verify():
        if revoked:
            raise RuntimeError("CUSTODIAN_EXECUTION_REVOKED")
    process=owned.OriginalJobProcess(temporary.value,verify)

    provider=provider_module.ProbeProviders.__new__(provider_module.ProbeProviders)
    provider.__dict__.update(process=None,held=None,original_identity=None,failure_set=False,secondary_errors=[],
                             primitives=types.SimpleNamespace(exports={"HeldNativeProcess":held_type}))
    providers={name:empty for name in session_module.PROVIDER_NAMES}
    providers.update(prepare_once=lambda *_:dict(executable=sys.executable,entry="witness",work=str(root),
                                    lockRows=[],entryPin={},sourceProof={}),
                     observe_original=provider.observe_original)
    script="from pathlib import Path; Path('effect').touch(exist_ok=False)"
    if mode=="nonzero":
        script+=";raise SystemExit(17)"
    if mode=="revoked_after_resume":
        script="from pathlib import Path; import time; Path('ready').touch(exist_ok=False); time.sleep(20)"
    def spawn(executable,entry,work):
        assert (executable,entry,work)==(sys.executable,"witness",str(root))
        calls.append("spawn")
        return process.create_suspended_once([executable,"-I","-S","-B","-c",script],work)
    def resume(supplied):
        nonlocal revoked
        assert supplied is process is session.process
        assert session.held.identity()==session.native_identity and not (root/"effect").exists()
        if mode=="revoked_before_resume":
            revoked=True
        process.resume_once(session.held)

    session=session_module.ApiProbeSession(scope,budget=types.SimpleNamespace(require_running=empty,check=empty),
        providers=providers,components=dict(spawn_native=spawn,verify_after_capture=resume,
            HeldNativeProcess=held_type,NativeReadLocks=ReadLocks))
    try:
        assert session.prepare_once()["state"]=="PREPARED"
        if mode=="membership_refused":
            original_member=api.member_is_bound
            api.member_is_bound=lambda *args:False
            try:
                forbidden(session.start_once,"JOB_MEMBERSHIP")
            finally:
                api.member_is_bound=original_member
            assert process._OriginalJobProcess__job is None and session.state=="HOLD"
            api.checked(api.close(job))
            job=None
            info=process._OriginalJobProcess__information
            assert wait(info.process,5000)==0 and not (root/"effect").exists()
            forbidden(session.start_once,"API_PROBE_FAILED_NO_RETRY")
            assert calls==["spawn"]
            return dict(case=mode,exitCode=api.code(info.process),sameHandleObserved=True,
                        finalizationEligible=False,revoked=True,nativeStarts=1,
                        temporaryJobHandleSurrendered=True)
        if mode=="revoked_before_resume":
            forbidden(session.start_once,"CUSTODIAN_EXECUTION_REVOKED")
        else:
            assert session.start_once()["state"]=="RUNNING"
            if mode=="revoked_after_resume":
                deadline=time.monotonic()+8
                while not (root/"ready").exists():
                    assert time.monotonic()<deadline
                    time.sleep(.02)
                revoked=True
        if revoked:
            api.checked(api.close(job))
            job=None
        assert wait(process._handle,10000)==0
        observed=session.observe_original()
        assert observed["state"]=="ORIGINAL_HANDLE_EXIT_OBSERVED" and observed["identityTrusted"]
        facts=exit_module.OriginalExitFacts(process,session.held,held_type)
        if revoked:
            code="ACTOR_OR_STICKY_FAILURE" if mode=="revoked_before_resume" else "CUSTODIAN_EXECUTION_REVOKED"
            forbidden(facts.collect,code)
            forbidden(provider._exit_zero,code)
        elif mode=="nonzero":
            forbidden(facts.collect,"ORIGINAL_ZERO_EXIT_REQUIRED")
            forbidden(provider._exit_zero,"ORIGINAL_ZERO_EXIT_REQUIRED")
        else:
            provider._exit_zero()
            exact=facts.collect()
            assert exact["pid"]==process.pid and exact["creationFiletime"]==session.native_identity["processCreationFileTime"]
        assert bool((root/"effect").exists()) is (not revoked)
        forbidden(session.start_once,"API_PROBE_FAILED_NO_RETRY" if mode=="revoked_before_resume" else "API_PROBE_START_CONSUMED")
        assert calls==["spawn"]
        return dict(case=mode,exitCode=observed["exitCode"],sameHandleObserved=True,
                    finalizationEligible=mode=="valid",revoked=revoked,nativeStarts=1)
    finally:
        if job is not None:
            api.checked(api.close(job))
        info=process._OriginalJobProcess__information
        if info is not None:
            assert wait(info.process,5000)==0
            api.checked(api.close(info.thread))
            api.checked(api.close(info.process))


def main():
    assert os.environ["COMPUTERNAME"].upper()=="DSG-SHARED"
    sys.modules["candidate"]=types.ModuleType("candidate")
    api=candidate("job_api")
    owned=candidate("probe_job_process")
    binding=candidate("primitive_binding")
    candidate("release_custody")
    candidate("probe_storage_custody")
    provider=candidate("probe_providers")
    session=candidate("probe_session")
    exit_module=candidate("probe_original_exit")
    held=primitive_type(binding,owned.OriginalJobProcess)
    forbidden(lambda:held(object.__new__(subprocess.Popen)),"HELD_PROCESS_JOB_HANDLE_REQUIRED")
    cases=[]
    with tempfile.TemporaryDirectory(dir=SCRATCH,prefix="DSG-owned-job-") as tmp:
        for mode in ("valid","nonzero","revoked_before_resume","revoked_after_resume","membership_refused"):
            folder=Path(tmp)/mode
            folder.mkdir()
            cases.append(run(folder,mode,api,owned,held,provider,session,exit_module))
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(dict(schema="BKL046_R17_LAUNCHER_ORIGINAL_JOB_HANDLE_V1",cases=cases,
                       canonicalRegistryAccesses=0,nativeAdmissionRequested=False,pixInsightStarted=False),
                  out,sort_keys=True,indent=2)
        out.write("\n")


if __name__=="__main__":
    main()
