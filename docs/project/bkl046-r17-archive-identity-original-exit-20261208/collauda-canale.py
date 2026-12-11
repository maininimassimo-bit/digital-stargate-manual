"""Exercise the actual parent wire, release method and installed-shape provider on NTFS."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import sys
import tempfile
import types

ROOT = Path(__file__).resolve().parent
SCRATCH = Path(r"O:\dsg-shared-runtime-v3")
RESERVATION = "c99236a3-8900-4bfc-aae7-bb0e1bc6fa87"
SCOPE = dict(operationRef="c"*32, sessionNonce="d"*32, planSha256="e"*64, implementationSha256="f"*64)


def load(name):
    file = ROOT/"candidato"/(name+".py")
    module = types.ModuleType("candidate."+name)
    sys.modules[module.__name__] = module
    exec(compile(file.read_bytes(), str(file), "exec"), module.__dict__)
    return module


def empty(*args):
    return None


class Retainer:
    handlers_armed = True

    def raise_if_requested(self):
        pass

    def retain_forever(self, error):
        raise RuntimeError("RETAINED") from error


def record_identity(files, path):
    with files.reader(path) as (handle, _):
        volume, identity = files.identity(handle)
    return [str(volume), identity.hex()]


def execute(mode, root, modules, pipe=False):
    candidate, storage, api, runtime, wire, entry = modules
    folder = root/("api-probe-"+SCOPE["operationRef"])
    folder.mkdir()
    files = candidate.WindowsFiles()
    pins = []
    expected = {}
    payloads = {"operation-prefinal.zip":b"immutable fixture archive",
                "postexit-accounting.json":b'{"scientificAcceptance":false}'}
    for leaf, raw in payloads.items():
        path = folder/leaf
        path.write_bytes(raw)
        pins.append(candidate.pin(path,raw))
        expected[leaf] = dict(identity=record_identity(files,path),sha256=sha256(raw).hexdigest(),
                              byteLength=len(raw))
    with files.directory(folder) as handle:
        volume, identity = files.identity(handle)
    proof = dict(operation=SCOPE["operationRef"], reservation=RESERVATION,
                 directory=[str(volume),identity.hex()], records=expected)

    provider = candidate.ProbeProviders.__new__(candidate.ProbeProviders)
    provider.__dict__.update(_scope=SCOPE, _archive_reservation=RESERVATION,
                             permanent_root=folder, permanent_records=pins, final_result={},
                             _permanent_member_ids={leaf:(int(value["identity"][0]),bytes.fromhex(value["identity"][1]))
                                                    for leaf,value in expected.items()},
                             failure_set=False, secondary_errors=[], _archive_release_proof=None,
                             verify_scope=empty, _exit_zero=empty,
                             permanent_binding=storage.ArchiveDirectoryBinding.capture(folder,folder.stat().st_dev),
                             store=types.SimpleNamespace(verify_retained=empty))
    observed = dict(state="ORIGINAL_HANDLE_EXIT_OBSERVED",exitCode=0,identityTrusted=True)
    provider.observe_original=lambda *args:observed
    budget = types.SimpleNamespace(require_running=empty,check=empty)
    session = api.ApiProbeSession(SCOPE, budget=budget,
        providers={name:getattr(provider,name) for name in api.PROVIDER_NAMES},
        components={name:empty for name in api.COMPONENT_NAMES})

    def release_source_locks():
        if mode=="source_close_failed":
            raise ValueError("FIXTURE_SOURCE_CLOSE")
        if mode=="late_file_mutation":
            (folder/"postexit-accounting.json").write_bytes(b"late change")

    def prepare():
        session.state="CLOSED_RETAINED_LOCKS_HELD"
        session.held=object()
        session.final_result={}
        session.source_locks=types.SimpleNamespace(release=release_source_locks)
        if mode=="wrong_bytes":
            (folder/"postexit-accounting.json").write_bytes(b"X"*len(payloads["postexit-accounting.json"]))
        return session.status()

    session.prepare_once=prepare
    factory=types.SimpleNamespace(create_once=lambda scope:dict(session=session,providers=provider))
    commands={
        "ok":["status","prepare","release","exit"],
        "exit_before_release":["status","prepare","exit"],
        "wrong_bytes":["status","prepare","release","exit"],
        "source_close_failed":["status","prepare","release","exit"],
        "late_file_mutation":["status","prepare","release","exit"],
        "forged_request":["status","prepare","release","exit"],
    }[mode]
    frames=[]
    for index,name in enumerate(commands,1):
        command=dict(protocol="DSG_CAL_API_PARENT_COMMAND_V1",scope=SCOPE,sequence=index,command=name,payload=None)
        if mode=="forged_request" and name=="exit":
            command["archiveProof"]=proof
        frames.append(wire.encode(command))
    if pipe:
        original=entry.ParentRunOwner(factory,Retainer(),sys.stdin.buffer,sys.stdout.buffer,wire=wire,runtime=runtime)
        assert original.run_once()==0
        return
    output=BytesIO()
    original=entry.ParentRunOwner(factory,Retainer(),BytesIO(b"".join(frames)),output,wire=wire,runtime=runtime)
    retained=None
    try:
        assert original.run_once()==0
    except RuntimeError as err:
        assert str(err)=="RETAINED"
        retained=str(original.loop.error)
    replies=[json.loads(line) for line in output.getvalue().splitlines()]
    success=mode in {"ok","late_file_mutation"}
    assert (retained is None)==success, (mode,retained)
    assert all("archiveProof" not in msg and "archiveProof" not in msg["result"] and msg["parentExit0Eligible"] is False for msg in replies if msg["command"]!="exit")
    if success:
        final=replies[-1]
        assert final["command"]=="exit" and final["parentExit0Eligible"] is True
        assert final["result"]["archiveProof"]==proof and final["scientificAcceptance"] is False
        if mode=="late_file_mutation":
            assert sha256((folder/"postexit-accounting.json").read_bytes()).hexdigest()!=proof["records"]["postexit-accounting.json"]["sha256"]
    else:
        errors={"exit_before_release":"FORMAL_COMPLETION_REQUIRED","wrong_bytes":"PERMANENT_ARCHIVE_CHANGED",
                "source_close_failed":"FIXTURE_SOURCE_CLOSE","forged_request":"EXACT_REQUEST"}
        assert errors[mode] in retained,(mode,retained)
        assert not any("archiveProof" in value or "archiveProof" in value["result"] or value["parentExit0Eligible"] for value in replies)
    return dict(exitEligible=success,proofFromOriginalRelease=success,retainedReason=retained,
                bytesAfterReleaseChanged=mode=="late_file_mutation",
                replies=[row["command"] for row in replies])


def main():
    assert os.environ["COMPUTERNAME"].upper()=="DSG-SHARED"
    sys.modules["candidate"]=types.ModuleType("candidate")
    load("release_custody")
    load("launch_custody")
    storage=load("probe_storage_custody")
    modules=(load("probe_providers"),storage,load("probe_session"),load("probe_runtime_bridge"),
             load("probe_transport"),load("probe_parent_run"))
    results={}
    with tempfile.TemporaryDirectory(dir=SCRATCH,prefix="DSG-parent-wire-") as tmp:
        if sys.argv[1]=="--pipe":
            execute("ok",Path(tmp),modules,pipe=True)
            return
        for mode in ("ok","exit_before_release","wrong_bytes","source_close_failed","late_file_mutation","forged_request"):
            root=Path(tmp)/mode
            root.mkdir()
            results[mode]=execute(mode,root,modules)
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as file:
        json.dump(dict(schema="BKL046_R17_ORIGINAL_PARENT_ARCHIVE_PROOF_REPLICA",cases=results,
                       canonicalRegistryAccesses=0,nativeAdmissionRequested=False,pixInsightStarted=False),
                  file,indent=2,sort_keys=True)
        file.write("\n")


if __name__=="__main__":
    main()
