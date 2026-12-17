"""Original wire with reviewed components and an isolated pre-finalization fixture."""
from hashlib import sha256
from io import BytesIO
import json
import ctypes
import time
import os
from pathlib import Path
from contextlib import contextmanager
import runpy
import sys
import types
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent


def module(name, pins):
    leaf = name + ".py"
    path = ROOT / "candidato" / leaf
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == pins[leaf]
    result = types.ModuleType("candidate." + name)
    sys.modules[result.__name__] = result
    exec(compile(raw, str(path), "exec"), result.__dict__)
    return result


def noop(*args):
    return None


class Retainer:
    handlers_armed = True

    def raise_if_requested(self):
        pass

    def retain_forever(self, error):
        raise RuntimeError("RETAINED") from error


def write_exclusive(path, raw, *, owner=None):
    with path.open("xb") as file:
        assert file.write(raw) == len(raw)
        file.flush()
        os.fsync(file.fileno())


def read_regular(path, root, *, limit):
    path = Path(path)
    assert path.parent == root and not path.lstat().st_file_attributes & 0x400
    with path.open("rb") as file:
        data = file.read(limit + 1)
    if len(data) > limit:
        raise ValueError("REPLICA_READ_LIMIT")
    return data


def run(folder, mode, pins, scope, plan_pin):
    assert folder.name == scope["operationRef"] and folder.drive == "O:"
    assert folder.parent.name.startswith("DSG-protocol-")
    package = types.ModuleType("candidate")
    sys.modules["candidate"] = package
    for name in ("probe_storage_custody", "release_custody", "pubblica"):
        module(name, pins)
    storage = sys.modules["candidate.probe_storage_custody"]
    provider_module = module("probe_providers", pins)
    session_module = module("probe_session", pins)
    runtime = module("probe_runtime_bridge", pins)
    wire = module("probe_transport", pins)
    entry = module("probe_parent_run", pins)

    assert plan_pin["sha256"]==scope["planSha256"]
    seconds=sys.modules["bound_plan"].read_bound_seconds(plan_pin,project_root=folder/"project")
    entry.publish_launch_identity()
    job_api=sys.modules["job_api"]
    original_budget=runpy.run_path(str(ROOT/"banco-budget.py"))["original_budget"]()
    handoff,job,anchor,execution_budget,event,require_execution=sys.modules["parent-job-budget"].accept_and_confirm(
        reviewed_seconds=seconds,budget_type=original_budget)
    handoff.require_live()

    state = folder.parent / "state"
    event_api=sys.modules["revocation_event"]
    assert not event_api.set_event(event) and ctypes.get_last_error()==5
    require_execution()
    if mode=="denied-signal-rights":
        print("PARENT_WAIT_ONLY_EVENT_VERIFIED",file=sys.stderr,flush=True)
    claim = json.loads((state / "active.json").read_bytes())
    reservation = claim["reservation"]
    assert claim["operation"] == scope["operationRef"] and claim["milestone"] == "BKL-051"
    acquired = json.loads((state / (reservation+"-acquired.json")).read_bytes())
    original = json.loads((state / (reservation+"-original.json")).read_bytes())
    assert claim == acquired and original["pid"] == os.getpid()
    assert handoff.guardian[1][0] == claim["coordinatorPid"]
    assert str(handoff.api.process_identity(handoff.api.current())[1]) == str(original["creationFiletime"])

    archive = folder / "archive"
    assert archive.is_dir()
    capsule = folder / "capsule"
    capsule.mkdir()
    payload = BytesIO()
    with ZipFile(payload, "w") as zipped:
        zipped.writestr(ZipInfo("operation/probe-receipt.json"), b'{"fixture":true}')
    raw = payload.getvalue()
    write_exclusive(capsule / "operation-prefinal.zip", raw)
    proof = dict(capsule=str(capsule), zipSha256=sha256(raw).hexdigest(), zipBytes=len(raw))

    @contextmanager
    def witness_exit():
        require_execution()
        code="from pathlib import Path; Path('witness-effect').touch(exist_ok=False)"
        if mode=="revoked-after-resume":
            code="from pathlib import Path; import time; Path('witness-ready').touch(exist_ok=False); time.sleep(20)"
        information=job_api.spawn_suspended(job,[sys.executable,"-I","-S","-B","-c",code],str(folder))
        try:
            assert job_api.member_is_bound(information.process,job)
            assert job_api.close(job)
            identity=handoff.api.process_identity(information.process)
            assert identity[0]==information.pid
            if mode!="revoked-before-resume":
                require_execution()
                assert job_api.resume(information.thread)==1
            if mode=="revoked-after-resume":
                deadline=time.monotonic()+5
                while not (folder/"witness-ready").exists():
                    assert time.monotonic()<deadline
                    time.sleep(.02)
            if mode in {"revoked-before-resume","revoked-after-resume"}:
                (folder/"trigger-revocation").touch(exist_ok=False)
                assert event_api.wait_event(event,5000)==0
                assert handoff.api.wait(information.process,5000)==0
                assert handoff.api.process_identity(information.process)==identity
                try:
                    require_execution()
                except RuntimeError as err:
                    assert str(err)=="CUSTODIAN_EXECUTION_REVOKED"
                else:
                    raise AssertionError("Revocation not reported to original parent")
                assert not (folder/"witness-effect").exists()
                print("PARENT_ORIGINAL_EVENT_REVOKED:"+str(job_api.code(information.process)),file=sys.stderr,flush=True)
                yield None
            else:
                assert handoff.api.wait(information.process,5000)==0
                assert handoff.api.process_identity(information.process)==identity
                require_execution()
                yield job_api.code(information.process)
        finally:
            assert job_api.close(information.thread)
            assert job_api.close(information.process)

    with witness_exit() as witness_code:
        if witness_code is None:
            return 1
        assert witness_code==0

        def verify(stage, binding):
            assert binding == scope
            require_execution()

        def verify_exit():
            assert witness_code == 0

        def snapshot(*args, verify_original_exit):
            verify_original_exit()
            return proof

        provider = provider_module.ProbeProviders.__new__(provider_module.ProbeProviders)
        provider.__dict__.update(
            _scope=scope, _archive_reservation=reservation, failure_set=False, secondary_errors=[],
            _archive_release_proof=None, permanent_binding=None, permanent_records=None, final_result=None,
            preparation=None, classification=None, ui_review=None, verify_scope=verify, _exit_zero=verify_exit,
            archive_binding=storage.ArchiveDirectoryBinding.capture(archive, archive.stat().st_dev),
            evidence=types.SimpleNamespace(read_regular=read_regular),
            primitives=types.SimpleNamespace(exports={"write_exclusive":write_exclusive}),
            store=types.SimpleNamespace(snapshot_after_exit_once=snapshot,verify_retained=noop,
                               create_once=lambda leaf,data:write_exclusive(capsule / leaf,data)),
            _source_rows=[])
        observed = dict(state="ORIGINAL_HANDLE_EXIT_OBSERVED",exitCode=0,identityTrusted=True)
        provider.observe_original=lambda *args:observed
        budget = types.SimpleNamespace(require_running=noop,check=noop)
        session = session_module.ApiProbeSession(scope,budget=budget,
            providers={name:getattr(provider,name) for name in session_module.PROVIDER_NAMES},
            components={name:noop for name in session_module.COMPONENT_NAMES})

        def prepare():
            session.state="CLOSED_RETAINED_LOCKS_HELD"
            session.held=object()
            session.source_locks=types.SimpleNamespace(release=noop)
            session.final_result=provider.finalize_after_exit(None,None,None,None,None,observed)
            if mode=="altered-before-exit":
                account=provider.permanent_root/"postexit-accounting.json"
                first=account.read_bytes()
                changed=first.replace(b'"sharedReleasePerformed":false',b'"sharedReleasePerformed":true ')
                assert first!=changed and len(first)==len(changed)
                account.write_bytes(changed)
            return session.status()

        session.prepare_once=prepare
        factory=types.SimpleNamespace(create_once=lambda binding:dict(session=session,providers=provider))
        supervisor=entry.ParentRunOwner(factory,Retainer(),sys.stdin.buffer.raw,sys.stdout.buffer,
                                       wire=wire,runtime=runtime)
        try:
            return supervisor.run_once()
        except RuntimeError as err:
            if (mode=="altered-before-exit" and str(err)=="RETAINED" and
                    "PERMANENT_ARCHIVE_CHANGED" in str(supervisor.loop.error)):
                return 1
            raise
