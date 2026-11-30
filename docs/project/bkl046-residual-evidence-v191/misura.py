"""Verify exclusive publication against real Windows witnesses and the existing Node reader."""
from hashlib import sha256
import json
from pathlib import Path
import secrets
import subprocess
import sys
import time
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
    folder = directory / scenario
    folder.mkdir()
    (folder / "output").mkdir()
    nonce = secrets.token_hex(32)
    child = subprocess.Popen([node, str(fixture), "parent", str(folder), nonce],
                             stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                             creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        leaf = folder / "helper-ready.json"
        deadline = time.monotonic() + 8
        while not leaf.exists() or (folder / "helper-ready.tmp").exists():
            assert child.poll() is None and time.monotonic() < deadline, "fixture readiness"
            time.sleep(0.02)
        collector = modules["collector"]
        watcher = collector.ProcessObservers(modules["r4"].toolhelp)
        with watcher.open(child.pid) as handle:
            facts = watcher.sample({child.pid: handle})[child.pid]
        pid = json.loads(leaf.read_bytes())["pid"]
        generation = "a" * 64
        code_pin = sha256(fixture.read_bytes()).hexdigest()
        launch = dict(launchNonce=nonce, generation=generation, helperSha256=code_pin,
                      helperPid=pid + (scenario == "wrong-external-pid"),
                      binding=dict(reservation="17d2152d-42ec-4628-a4e9-2a0c4b563cda",
                                   pid=child.pid, creationFiletime=str(facts["creationFiletime"]),
                                   descriptorSha256="b" * 64, bindingSha256="c" * 64))

        def context(lease, helper):
            return dict(binding=dict(lease, peerPid=child.pid, **helper))

        checks = 0

        def current(_context):
            nonlocal checks
            checks += 1
            if (scenario == "changed-before-link" and checks == 2
                    or scenario == "changed-after-link" and checks == 3):
                return "0" * 64
            return generation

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
                "changed-before-link": "authority generation changed",
                "changed-after-link": "authority generation changed",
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
                            str(pid), str(child.pid), str(stamp)], check=True, timeout=8)
        elif scenario == "collision":
            assert final.read_bytes() == b"preexisting"
        else:
            assert final.exists() == (scenario == "changed-after-link")
        return dict(acknowledged=result is not None, finalFilePresent=final.exists(),
                    nodeReadback=scenario == "success", storageOpened=False)
    finally:
        child.stdin.close()
        assert child.wait(timeout=8) == 0


def main():
    spec = json.loads((ROOT / "protocollo.json").read_bytes())
    modules = {name: load(spec["pins"][name], name)
               for name in ("binding", "collector", "r4", "rendezvous", "supervisore")}
    fixture, _ = load_bytes(spec["pins"]["fixture"])
    load_bytes(spec["pins"]["announce"])
    reader, _ = load_bytes(spec["pins"]["reader"])
    load_bytes(spec["pins"]["nodeReadback"])
    directory = Path(sys.argv[1])
    assert directory.resolve().parent == ROOT and directory.name in {"prova", "replay"}
    directory.mkdir()
    rows = {name: exercise(directory, name, modules, fixture, reader, sys.argv[2])
            for name in spec["scenarios"]}
    report = dict(schema="BKL046_DRIZZLE_SUPERVISOR_HANDOFF_ISOLATED_V1", scenarios=rows,
                  windowsIdentityObserved=True, authorityGenerationSimulated=True,
                  nativeExecutions=0, scientificClosures=0, admissionRequested=False)
    raw = (json.dumps(report, sort_keys=True) + "\n").encode()
    (directory / "riepilogo.json").write_bytes(raw)
    print(raw.decode(), end="")


if __name__ == "__main__":
    main()
