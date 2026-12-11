from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import ModuleType

ROOT = Path(__file__).resolve().parent


def load(entry, name):
    file = ROOT / entry["path"]
    raw = file.read_bytes()
    assert sha256(raw).hexdigest() == entry["sha256"], file
    result = ModuleType(name)
    result.__file__ = str(file)
    sys.modules[name] = result
    exec(compile(raw, str(file), "exec"), result.__dict__)
    return result


def exercise(directory, scenario, modules):
    state = directory / scenario
    state.mkdir()
    guard, admission, r4, collector = (modules[key] for key in ("guardian", "admission", "r4", "collector"))
    watcher = collector.ProcessObservers(r4.toolhelp)
    with ExitStack() as cleanup:
        lease = guard.start([ROOT / "guardian.py", "--guardian", admission.ROOT, state])
        cleanup.callback(guard.cleanup, lease)
        events = guard.ready(lease.stdout)
        reservation = guard.receive(events, "LEASE_READY")["reservation"]
        child = guard.start(["-c", "import sys; sys.stdin.readline()"])
        cleanup.callback(guard.cleanup, child)
        birth = guard.born(child)
        guard.send(lease, dict(command="BIND_ORIGINAL", pid=child.pid, creationFiletime=birth))
        ack = guard.receive(events, "ORIGINAL_BOUND")
        services = modules["services"]
        policy=dict(subjectSha256="a"*64,descriptorSha256="b"*64)
        frame=services.collect_binding(ack,lease.pid,policy,state=state,watcher=watcher,
                                       read_records=collector.read_records,observe_bound=admission.observe_bound)
        assert frame["parentPid"]==child.pid and frame["reservation"]==reservation
        assert frame["guardianCreationFiletime"]==guard.born(lease)
        (state/"output").mkdir()
        (state/"output/layout.f32le").write_bytes(services.LAYOUT)
        (state/"capture.bmp").write_bytes(b"BM owned-window fixture")
        (state/"owned-console.log").write_bytes(b"owned-console fixture")
        identity=dict(pid=child.pid+1,creationFiletime=birth)
        terminal=dict(schema="BKL046_PIPE_LAYOUT_NATIVE_SMOKE_RECEIPT_V2",reservation=reservation,
                      descriptorSha256=frame["descriptorSha256"],childPid=identity["pid"],
                      childCreationFiletime=identity["creationFiletime"],
                      layout=dict(bytes=12,sha256=services.digest(services.LAYOUT)),
                      drizzleIntegrationCalls=0,helperExitCode=0)

        def put(name,row):
            raw=json.dumps(row,sort_keys=True).encode()
            (state/name).write_bytes(raw)
            return services.digest(raw)

        terminal_pin=put("terminal.json",terminal)
        normal_pin=put("normal-exit.json",dict(schema="BKL046_LAYOUT_ORIGINAL_NORMAL_EXIT_V1",
                       reservation=reservation,childExitCode=0,scientificClosures=0,window=identity,
                       terminalSha256=terminal_pin,captureSha256=services.digest((state/"capture.bmp").read_bytes()),
                       consoleSha256=services.digest((state/"owned-console.log").read_bytes())))
        put("parent-exit.json",dict({key:frame[key] for key in
             ("operation","reservation","parentPid","parentCreationFiletime","subjectSha256","descriptorSha256")},
             schema="BKL046_DRIZZLE_PARENT_EXIT_V1",normalExitSha256=normal_pin))
        if scenario=="foreign-frame":
            frame["subjectSha256"]="0"*64
        if scenario=="capture-changed":
            (state/"capture.bmp").write_bytes(b"BM changed")
        if scenario=="layout-changed":
            (state/"output/layout.f32le").write_bytes(bytes(12))
        failure=None
        try:
            assert services.verify_exit(state,frame,collector.read_stable)
        except ValueError as error:
            failure=str(error)
        child.stdin.close()
        assert child.wait(timeout=8) == 0
        if scenario == "success":
            assert failure is None
            guard.send(lease, dict(command="RELEASE"))
            guard.receive(events, "LEASE_RELEASED")
            assert lease.wait(timeout=8) == 0 and not (state / "active.json").exists()
        else:
            assert failure=={"foreign-frame":"parent exit evidence differs",
                "capture-changed":"normal exit or artifact pin differs",
                "layout-changed":"native layout exit context differs"}[scenario]
            if not lease.stdin.closed:
                lease.stdin.close()
            assert lease.wait(timeout=8) == 3 and (state / "active.json").exists()
        return dict(refusal=failure, valid=scenario=="success", released=scenario=="success")


def main():
    spec = json.loads((ROOT/"protocollo.json").read_bytes())
    modules = {key:load(row,key) for key,row in spec["pins"].items()}
    admission = modules["admission"]
    assert admission.installed_state(modules["collector"].read_stable) == admission.ROOT/"state"
    results = Path(sys.argv[1])
    results.mkdir()
    cases = {name:exercise(results,name,modules) for name in spec["scenarios"]}
    report = dict(schema="BKL046_DRIZZLE_OPERATOR_SERVICES_ISOLATED_V1",scenarios=cases,
                  canonicalDescriptorVerified=True, canonicalRegistryOpened=False,
                  realIsolatedR4=True,exitArtifactsFixture=True, admissionRequested=False,nativeExecutions=0,scientificClosures=0)
    (results/"riepilogo.json").write_text(json.dumps(report,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(report,sort_keys=True))


if __name__ == "__main__":
    main()
