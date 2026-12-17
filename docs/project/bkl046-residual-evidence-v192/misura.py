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


def exercise(directory, scenario, modules, fixture, reader, node):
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
        code_pin = sha256(fixture.read_bytes()).hexdigest()
        launch = dict(launchNonce=nonce, generation=generation, helperSha256=code_pin,
                      helperPid=pid + (scenario == "wrong-external-pid"),
                      binding=dict(reservation=reserved, pid=peer, creationFiletime=str(facts["creationFiletime"]),
                                   descriptorSha256="b" * 64, bindingSha256="c" * 64))
        expected = dict(operation=json.loads(records[0][0])["operation"], reservation=reserved,
                        operatorPid=bound["callerPid"], guardianPid=lease.pid, pid=child.pid,
                        creationFiletime=birth, peerPid=peer, peerCreationFiletime=str(facts["creationFiletime"]),
                        helperPid=pid, helperCreationFiletime=str(found[pid]["creationFiletime"]))
        verify = cleanup.enter_context(modules["autorita"].observe_authority(
            state, expected, watcher, collector.read_records))

        def context(scientific, helper):
            return dict(binding=dict(scientific, peerPid=peer, **helper))

        checks = 0

        def current(_context):
            nonlocal checks
            checks += 1
            if (scenario == "changed-before-link" and checks == 2
                    or scenario == "changed-after-link" and checks == 3):
                record = state / (reserved + "-original.json")
                record.write_bytes(record.read_bytes() + b" ")
            return verify()

        def verify_code(_helper, pin):
            return scenario != "wrong-code" and sha256(fixture.read_bytes()).hexdigest() == pin

        stamp = time.time_ns() // 1_000_000
        times = iter((stamp, stamp + 15000) if scenario == "expired-before-link" else (stamp,) * 3)
        final = folder / "handoff.json"
        if scenario == "collision":
            final.write_bytes(b"preexisting")
        result = None
        try:
            result = modules["supervisore"].publish_handoff(
                folder, launch, facts, context, current, verify_code,
                pin_helper=modules["rendezvous"].pin_helper, observer=watcher,
                read_stable=collector.read_stable, now_ms=lambda: next(times))
        except ValueError as error:
            expected = {
                "collision": "handoff already published",
                "changed-before-link": "R4 identity or records changed",
                "changed-after-link": "R4 identity or records changed",
                "wrong-code": "helper code changed",
                "wrong-external-pid": "helper does not match ExternalProcess",
                "expired-before-link": "handoff expired before publication",
            }
            assert str(error) == expected[scenario]
        else:
            assert scenario == "success"
        if scenario == "success":
            assert result["helperPid"] == pid and result["launchNonce"] == nonce
            assert result["generation"] == generation and result["helperReadySha256"] == sha256(leaf.read_bytes()).hexdigest()
            assert result["sha256"] == sha256(final.read_bytes()).hexdigest()
            subprocess.run([node, str(ROOT / "rileggi.cjs"), str(reader), str(folder), result["sha256"],
                            str(pid), str(peer), str(stamp)], check=True, timeout=8)
        elif scenario == "collision":
            assert final.read_bytes() == b"preexisting"
        else:
            assert final.exists() == (scenario == "changed-after-link")
        child.stdin.close()
        assert child.wait(timeout=8) == 0
        if scenario == "success":
            guard.send(lease, dict(command="RELEASE"))
            guard.receive(events, "LEASE_RELEASED")
            assert lease.wait(timeout=8) == 0 and not (state / "active.json").exists()
        else:
            lease.stdin.close()
            assert lease.wait(timeout=8) == 3 and (state / "active.json").exists()
        return dict(acknowledged=result is not None, finalFilePresent=final.exists(),
                    nodeReadback=scenario == "success", released=scenario == "success",
                    retained=scenario != "success")


def main():
    spec = json.loads((ROOT / "protocollo.json").read_bytes())
    modules = {name: load(spec["pins"][name], name)
               for name in ("binding", "collector", "r4", "rendezvous", "supervisore", "autorita", "guardian")}
    fixture, _ = load_bytes(spec["pins"]["fixture"])
    load_bytes(spec["pins"]["announce"])
    reader, _ = load_bytes(spec["pins"]["reader"])
    load_bytes(spec["pins"]["nodeReadback"])
    load_bytes(spec["pins"]["originalFixture"])
    directory = Path(sys.argv[1])
    assert directory.resolve().parent == ROOT and directory.name in {"prova", "replay"}
    directory.mkdir()
    rows = {name: exercise(directory, name, modules, fixture, reader, sys.argv[2])
            for name in spec["scenarios"]}
    report = dict(schema="BKL046_DRIZZLE_SUPERVISOR_HANDOFF_R4_ISOLATED_V1", scenarios=rows,
                  windowsIdentityObserved=True, actualR4Authority=True, canonicalRegistryAccessed=False,
                  nativeExecutions=0, scientificClosures=0, admissionRequested=False)
    raw = (json.dumps(report, sort_keys=True) + "\n").encode()
    (directory / "riepilogo.json").write_bytes(raw)
    print(raw.decode(), end="")


if __name__ == "__main__":
    main()
