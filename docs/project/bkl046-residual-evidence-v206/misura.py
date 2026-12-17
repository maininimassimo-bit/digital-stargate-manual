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
        expected = dict(operatorPid=ack["callerPid"], guardianPid=lease.pid, parentPid=child.pid,
                        guardianCreationFiletime=guard.born(lease), parentCreationFiletime=birth,
                        reservation=reservation, operation="CENTERED_DRIZZLE_OS_WITNESS_ONLY")
        if scenario == "foreign-filetime":
            expected["guardianCreationFiletime"] = str(int(expected["guardianCreationFiletime"]) + 1)
        failure = None
        try:
            with admission.observe_bound(state, expected, watcher, collector.read_records) as current:
                first = current()
                assert first["parentPid"] == child.pid and first["reservation"] == reservation
                assert "canonicalR4" not in first
                if scenario == "altered-record":
                    record = state / (reservation + "-original.json")
                    record.write_bytes(record.read_bytes() + b" ")
                if scenario == "guardian-exited":
                    lease.stdin.close()
                    assert lease.wait(timeout=8) == 3
                assert current() == first
        except ValueError as error:
            failure = str(error)
        child.stdin.close()
        assert child.wait(timeout=8) == 0
        if scenario == "success":
            assert failure is None
            guard.send(lease, dict(command="RELEASE"))
            guard.receive(events, "LEASE_RELEASED")
            assert lease.wait(timeout=8) == 0 and not (state / "active.json").exists()
        else:
            assert failure == {"foreign-filetime":"live admission process identity differs",
                "altered-record":"live admission bytes or identities changed",
                "guardian-exited":"ORIGINAL_PROCESS_NOT_LIVE"}[scenario]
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
    report = dict(schema="BKL046_DRIZZLE_CANONICAL_ADMISSION_READER_TEST_V1",scenarios=cases,
                  canonicalDescriptorVerified=True, canonicalRegistryOpened=False,
                  realIsolatedR4=True, admissionRequested=False,nativeExecutions=0,scientificClosures=0)
    (results/"riepilogo.json").write_text(json.dumps(report,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(report,sort_keys=True))


if __name__ == "__main__":
    main()
