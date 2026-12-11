"""Run the original archive writer, parent wire and guardian release on isolated NTFS."""
import importlib.util
import json
from pathlib import Path
import sys
import types

ROOT = Path(__file__).resolve().parent
SCRATCH = Path(r"O:\dsg-shared-runtime-v3")
SCOPE = dict(operationRef="c"*32, sessionNonce="d"*32, planSha256="e"*64, implementationSha256="f"*64)


def load(name):
    name_in_package = "candidate." + name
    spec = importlib.util.spec_from_file_location(name_in_package, ROOT / "candidato" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name_in_package] = module
    spec.loader.exec_module(module)
    return module


def empty(*args):
    return None


class Retainer:
    handlers_armed = True

    def raise_if_requested(self):
        pass

    def retain_forever(self, error):
        raise error


def guardian(root):
    coordinator = load("coordinator")
    state = root / "state"
    archive = root / "archive"
    archive.mkdir()
    with coordinator.WindowsFiles().directory(archive) as handle:
        identity = coordinator.WindowsFiles().identity(handle)
    lease = coordinator.Lease("BKL-051", SCOPE["operationRef"], state=state,
                              scanner=lambda: [], checked_release=True).acquire()
    reservation = lease.record["reservation"]
    lease.write_record(reservation + "-original.json", {"syntheticParent": True})
    print(json.dumps(lease.record), flush=True)
    try:
        request = json.loads(sys.stdin.buffer.readline(2049))
        assert set(request) == {"command", "archiveProof"} and request["command"] == "RELEASE"
        proof = request["archiveProof"]
        with coordinator.archive_release_custody(archive, identity, proof, SCOPE["operationRef"], reservation):
            lease.release_after_exit(0, archive_proof=proof)
        print(json.dumps({"status": "LEASE_RELEASED"}), flush=True)
        return 0
    except Exception as error:
        print(json.dumps({"status": "ARCHIVE_RETAINED", "reason": str(error)}), flush=True)
        return 1
    finally:
        lease.close_handle()


def parent(root, reservation):
    custody = load("release_custody")
    load("launch_custody")
    storage = load("probe_storage_custody")
    concrete = load("probe_providers")
    api = load("probe_session")
    runtime = load("probe_runtime_bridge")
    wire = load("probe_transport")
    entry = load("probe_parent_run")
    archive = root / "archive"
    files = custody.WindowsFiles()
    with files.directory(archive) as handle:
        identity = files.identity(handle)
    writer = custody.ArchivePublication(files=files, root=archive, root_identity=identity,
                                        operation=SCOPE["operationRef"], reservation=reservation, guard=empty)
    # The fixture begins after a simulated zero exit. Production supplies the
    # native evidence and UI review before reaching this publication boundary.
    published = writer.publish(b"isolated fixture scientific artifact", b'{"scientificAcceptance":false}')
    provider = concrete.ProbeProviders.__new__(concrete.ProbeProviders)
    provider.__dict__.update(_scope=SCOPE, _archive_reservation=reservation, permanent_root=writer.target,
                             permanent_records=list(published.values()), final_result={}, failure_set=False,
                             secondary_errors=[], _archive_release_proof=None, verify_scope=empty,
                             _exit_zero=empty, _permanent_member_ids=dict(writer.published_members),
                             permanent_binding=storage.ArchiveDirectoryBinding.capture(
                                 writer.target, writer.target.stat().st_dev),
                             store=types.SimpleNamespace(verify_retained=empty))
    provider.observe_original=lambda *args:dict(state="ORIGINAL_HANDLE_EXIT_OBSERVED",exitCode=0,identityTrusted=True)
    budget = types.SimpleNamespace(require_running=empty,check=empty)
    session = api.ApiProbeSession(SCOPE, budget=budget,
        providers={name:getattr(provider,name) for name in api.PROVIDER_NAMES},
        components={name:empty for name in api.COMPONENT_NAMES})

    def prepare():
        session.state="CLOSED_RETAINED_LOCKS_HELD"
        session.held=object()
        session.final_result={}
        session.source_locks=types.SimpleNamespace(release=empty)
        return session.status()

    session.prepare_once=prepare
    factory=types.SimpleNamespace(create_once=lambda scope:dict(session=session,providers=provider))
    original=entry.ParentRunOwner(factory,Retainer(),sys.stdin.buffer,sys.stdout.buffer,wire=wire,runtime=runtime)
    return original.run_once()


def main():
    root = Path(sys.argv[2]).resolve(strict=True)
    assert root.parent == SCRATCH and root.name.startswith("DSG-r7-exit-")
    package = types.ModuleType("candidate")
    package.__path__ = [str(ROOT / "candidato")]
    sys.modules["candidate"] = package
    if sys.argv[1] == "guardian":
        return guardian(root)
    assert sys.argv[1] == "parent"
    return parent(root, sys.argv[3])


if __name__ == "__main__":
    raise SystemExit(main())

