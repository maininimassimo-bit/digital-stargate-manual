"""Verify exclusive publication against real Windows witnesses and the existing Node reader."""
from hashlib import sha256
import json
from pathlib import Path
import secrets
import subprocess
import sys
import time
from contextlib import ExitStack
from types import ModuleType

ROOT = Path(__file__).resolve().parent


def load_bytes(row):
    path = ROOT / row["path"]
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == row["sha256"], path
    return path, raw


def load(row, name):
    path, raw = load_bytes(row)
    module = ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def exercise(directory, scenario, modules, fixture, node):
    state = directory / scenario
    state.mkdir()
    folder = directory / (scenario + "-handoff")
    folder.mkdir()
    (folder / "output").mkdir()
    nonce = secrets.token_hex(32)
    guard = modules["guardian"]
    r4_base = Path(modules["r4"].__file__).parent
    with ExitStack() as cleanup:
        lease = guard.start([ROOT / "guardian.py", "--guardian", r4_base, state])
        cleanup.callback(guard.cleanup, lease)
        events = guard.ready(lease.stdout)
        reserved = guard.receive(events, "LEASE_READY")["reservation"]
        child = subprocess.Popen([node, str(ROOT / "original.cjs"), str(fixture), str(folder), nonce],
                                 stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                 creationflags=subprocess.CREATE_NO_WINDOW)
        cleanup.callback(guard.cleanup, child)
        birth = guard.born(child)
        guard.send(lease, dict(command="BIND_ORIGINAL", pid=child.pid, creationFiletime=birth))
        bound = guard.receive(events, "ORIGINAL_BOUND")
        leaf = folder / "helper-ready.json"
        deadline = time.monotonic() + 8
        while not leaf.exists() or (folder / "helper-ready.tmp").exists():
            assert child.poll() is None and time.monotonic() < deadline, "fixture readiness"
            time.sleep(0.02)
        collector = modules["collector"]
        watcher = collector.ProcessObservers(modules["r4"].toolhelp)

        announcement = json.loads(leaf.read_bytes())
        pid, peer = announcement["pid"], announcement["parentPid"]
        with watcher.open(peer) as peer_handle, watcher.open(pid) as helper_handle:
            found = watcher.sample({peer: peer_handle, pid: helper_handle})
        facts = found[peer]
        records = collector.read_records(state, lease.pid)
        generation = sha256(records[0][0] + records[2][0]).hexdigest()
        expected = dict(operation="CENTERED_DRIZZLE_OS_WITNESS_ONLY", reservation=reserved,
                        operatorPid=bound["callerPid"], guardianPid=lease.pid, pid=child.pid,
                        creationFiletime=birth, peerPid=peer, peerCreationFiletime=str(facts["creationFiletime"]),
                        helperPid=pid, helperCreationFiletime=str(found[pid]["creationFiletime"]))
        identity = modules["native_identity"]
        api = identity._api()
        verify, verify_after_exit = cleanup.enter_context(modules["autorita"].observe_authority(
            state, expected, watcher, collector.read_records, lambda handle: identity.handle_facts(api, handle)))
        assert verify() == generation
        if scenario != "helper-still-live":
            code = 37 if scenario == "helper-failed" else 0
            (folder / "helper-exit.txt").write_text(str(code), encoding="ascii")
            deadline = time.monotonic() + 6
            marker = folder / "helper-exited.txt"
            while not marker.exists() or not marker.read_bytes():
                assert child.poll() is None and time.monotonic() < deadline
                time.sleep(0.02)
            assert int(marker.read_bytes()) == code and child.poll() is None
        if scenario == "record-changed-after-exit":
            record = state / (reserved + "-original.json")
            record.write_bytes(record.read_bytes() + b" ")
        refusal = None
        try:
            assert verify_after_exit() == generation == verify_after_exit()
        except ValueError as error:
            refusal = str(error)
        if scenario == "success":
            assert refusal is None and child.poll() is None
        else:
            assert refusal == ("R4 identity or records changed" if scenario == "record-changed-after-exit"
                               else "original helper has not exited successfully")
        child.stdin.close()
        assert child.wait(timeout=8) == 0
        if scenario == "success":
            guard.send(lease, dict(command="RELEASE"))
            guard.receive(events, "LEASE_RELEASED")
            assert lease.wait(timeout=8) == 0 and not (state / "active.json").exists()
        else:
            lease.stdin.close()
            assert lease.wait(timeout=8) == 3 and (state / "active.json").exists()
        return dict(continuityVerified=refusal is None, refusal=refusal,
                    isolatedRelease=scenario == "success", isolatedRetained=scenario != "success")


def main():
    spec = json.loads((ROOT / "protocollo.json").read_bytes())
    modules = {name: load(spec["pins"][name], name)
               for name in ("binding", "collector", "r4", "native_identity", "autorita", "guardian")}
    fixture, _ = load_bytes(spec["pins"]["fixture"])
    load_bytes(spec["pins"]["announce"])
    load_bytes(spec["pins"]["originalFixture"])
    directory = Path(sys.argv[1])
    assert directory.resolve().parent == ROOT and directory.name in {"prova", "replay"}
    directory.mkdir()
    rows = {name: exercise(directory, name, modules, fixture, sys.argv[2])
            for name in spec["scenarios"]}
    report = dict(schema="BKL046_DRIZZLE_R4_HELPER_EXIT_ISOLATED_V1", scenarios=rows,
                  windowsIdentityObserved=True, actualR4Authority=True, canonicalRegistryAccessed=False,
                  nativeExecutions=0, scientificClosures=0, admissionRequested=False)
    raw = (json.dumps(report, sort_keys=True) + "\n").encode()
    (directory / "riepilogo.json").write_bytes(raw)
    print(raw.decode(), end="")


if __name__ == "__main__":
    main()
