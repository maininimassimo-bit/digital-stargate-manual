"""Witness exact candidate process, held identity, provider and exit FILETIME."""
import ast
import secrets
from contextlib import contextmanager
from ctypes import wintypes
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


def factory_methods(storage,entry):
    file=ROOT/"candidato/probe_parent_factory.py"
    tree=ast.parse(file.read_bytes())
    wanted={"KERNEL","api","write_file","flush_file","invalid","RenameHeader",
            "rename_without_replace","permit_directory","publish_effects","job_start_callbacks","native_job_argv"}
    nodes=[]
    for node in tree.body:
        if isinstance(node,(ast.ClassDef,ast.FunctionDef)) and node.name in wanted:
            nodes.append(node)
        if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name) and node.targets[0].id in wanted:
            nodes.append(node)
    assert len(nodes)==len(wanted)
    def need(ok,reason):
        if not ok:raise ValueError(reason)
    namespace=dict(__name__="fixture_factory",c=ctypes,w=wintypes,contextmanager=contextmanager,
                   secrets=secrets,Path=Path,WindowsFiles=storage.WindowsFiles,probe_entry=entry,need=need)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(file),"exec"),namespace)
    return types.SimpleNamespace(**namespace)


def run(root,mode,api,owned,held_type,provider_module,session_module,exit_module,entry,factory_code):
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
    providers.update(observe_original=provider.observe_original)
    script="from pathlib import Path; assert Path('native-effects-permit.bin').is_file(); Path('effect').touch(exist_ok=False)"
    if mode=="nonzero":
        script+=";raise SystemExit(17)"
    if mode=="revoked_after_resume":
        script="from pathlib import Path; import time; assert Path('native-effects-permit.bin').is_file(); Path('ready').touch(exist_ok=False); time.sleep(20)"
    folder=root.resolve(strict=True)
    with factory_code.WindowsFiles().directory(folder) as directory:
        identity=factory_code.WindowsFiles().identity(directory)

    class LaunchCustody:
        def spawn_original_once(self, create, argv, work):
            verify()
            calls.append("spawn")
            self.original=create(argv,work)
            return self.original
        def verify_after_capture(self, candidate):
            assert candidate is self.original is process
            verify()

    def publisher(root,value,guard):
        nonlocal revoked
        assert session.held.identity()==session.native_identity and not (root/"effect").exists()
        if mode=="revoked_before_resume":
            revoked=True
        if mode=="publication_collision":
            (root/entry.FINAL).write_bytes(b"already here")
        result=factory_code.publish_effects(root,value,guard,identity)
        assert (root/entry.FINAL).read_bytes()==value and not (root/"effect").exists()
        if mode=="revoked_after_permit":
            revoked=True
        return result

    effects=entry.EffectsPermit(lambda *args,**kwargs:b"(function(){try {\r\n/* witness entry */\r\n",
                               folder,scope,publisher)
    def prepare(*args):
        data=effects.render([],scope,folder.as_posix(),deadline_epoch_milliseconds=2147483647000,
                            maximum_seconds=3600)
        file=folder/"entry.js"
        file.write_bytes(data)
        return dict(executable=sys.executable,entry=file.as_posix(),work=folder.as_posix(),
                    lockRows=[],entryPin=dict(path=file.as_posix(),byteLength=len(data),
                    sha256=sha256(data).hexdigest()),sourceProof={})
    providers["prepare_once"]=prepare
    factory=types.SimpleNamespace(_job_process=process,_require_job_execution=verify,
                      _launch_custody=LaunchCustody(),effects_permit=effects,
                      ui=types.SimpleNamespace(mark_launch_intent_once=empty))
    def witness_argv(image,entry_path):
        assert image==sys.executable and Path(entry_path).name=="entry.js"
        return [image,"-I","-S","-B","-c",script]
    spawn,resume=factory_code.job_start_callbacks(factory,witness_argv)

    session=session_module.ApiProbeSession(scope,budget=types.SimpleNamespace(require_running=empty,check=empty),
        providers=providers,components=dict(spawn_native=spawn,verify_after_capture=resume,
            HeldNativeProcess=held_type,NativeReadLocks=ReadLocks))
    factory.session=session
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
        if mode=="publication_collision":
            try:
                session.start_once()
            except OSError as error:
                assert error.winerror in {80,183}
            else:
                raise AssertionError("Unexpected permit overwrite")
            assert session.state=="HOLD" and session.held.identity()==session.native_identity
            api.checked(api.close(job))
            job=None
            info=process._OriginalJobProcess__information
            assert wait(info.process,5000)==0 and not (root/"effect").exists()
            assert (root/entry.FINAL).read_bytes()==b"already here"
            forbidden(session.start_once,"API_PROBE_FAILED_NO_RETRY")
            assert calls==["spawn"]
            return dict(case=mode,exitCode=api.code(info.process),sameHandleObserved=True,
                        finalizationEligible=False,revoked=True,nativeStarts=1,
                        originalPermitPreserved=True)
        if mode in {"revoked_before_resume","revoked_after_permit"}:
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
            code="CUSTODIAN_EXECUTION_REVOKED"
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
        assert (folder/entry.FINAL).exists() is (mode!="revoked_before_resume")
        forbidden(session.start_once,"API_PROBE_FAILED_NO_RETRY" if mode in {"revoked_before_resume","revoked_after_permit"} else "API_PROBE_START_CONSUMED")
        assert calls==["spawn"]
        return dict(case=mode,exitCode=observed["exitCode"],sameHandleObserved=True,
                    finalizationEligible=mode=="valid",revoked=revoked,nativeStarts=1,
                    permitPresent=(folder/entry.FINAL).exists())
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
    storage=candidate("release_custody")
    entry=candidate("probe_entry")
    factory_code=factory_methods(storage,entry)
    candidate("probe_storage_custody")
    provider=candidate("probe_providers")
    session=candidate("probe_session")
    exit_module=candidate("probe_original_exit")
    held=primitive_type(binding,owned.OriginalJobProcess)
    forbidden(lambda:held(object.__new__(subprocess.Popen)),"HELD_PROCESS_JOB_HANDLE_REQUIRED")
    cases=[]
    with tempfile.TemporaryDirectory(dir=SCRATCH,prefix="DSG-owned-job-") as tmp:
        for mode in ("valid","nonzero","revoked_before_resume","revoked_after_permit","revoked_after_resume","membership_refused","publication_collision"):
            folder=Path(tmp)/mode
            folder.mkdir()
            cases.append(run(folder,mode,api,owned,held,provider,session,exit_module,entry,factory_code))
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(dict(schema="BKL046_R17_FACTORY_JOB_EFFECTS_RESUME_V1",cases=cases,
                       canonicalRegistryAccesses=0,nativeAdmissionRequested=False,pixInsightStarted=False),
                  out,sort_keys=True,indent=2)
        out.write("\n")


if __name__=="__main__":
    main()
