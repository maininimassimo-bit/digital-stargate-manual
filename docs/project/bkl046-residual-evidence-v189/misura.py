"""Exercise the helper rendezvous against real Windows process identities."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
from types import ModuleType

ROOT = Path(__file__).resolve().parent


def load(file, pin, name):
    raw = file.read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin:
        raise RuntimeError("dependency pin mismatch: " + name)
    module = ModuleType(name)
    module.__file__ = str(file)
    sys.modules[name] = module
    exec(compile(raw, str(file), "exec"), module.__dict__)
    return module


def rejected(function, message):
    try:
        function()
    except ValueError as error:
        if str(error) == message:
            return
        raise
    raise AssertionError("accepted: " + message)


def main():
    config = json.loads((ROOT / "protocollo.json").read_bytes())
    modules = {}
    for name, dependency in config["pins"].items():
        file = ROOT / dependency["path"]
        modules[name] = load(file, dependency["sha256"], name)
    collector = modules["collector"]
    watcher = collector.ProcessObservers(modules["r4"].toolhelp)
    test = modules["rendezvous"]
    directory = Path(sys.argv[1])
    if directory.resolve().parent != ROOT or directory.name not in {"prova", "replay"}:
        raise ValueError("isolated test directory required")
    directory.mkdir()
    nonce = secrets.token_hex(32)
    node = sys.argv[2]
    child = subprocess.Popen([node, str(ROOT / "fixture.cjs"), "parent", str(directory), nonce],
                             stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
    announce = directory / "helper-ready.json"
    try:
        deadline = time.monotonic() + 8
        while not announce.exists() or (directory / "helper-ready.tmp").exists():
            if child.poll() is not None or time.monotonic() >= deadline:
                raise RuntimeError("owned fixture announcement missing")
            time.sleep(0.02)
        with watcher.open(child.pid) as handle:
            original = watcher.sample({child.pid: handle})[child.pid]
        raw = announce.read_bytes()
        facts = {}
        with test.pin_helper(directory, nonce, original, watcher, collector.read_stable) as (facts, current):
            assert facts["helperReadySha256"] == hashlib.sha256(raw).hexdigest()
            assert int(facts["helperCreationFiletime"]) >= original["creationFiletime"]
            current()
            collision = subprocess.run([node, str(ROOT / "fixture.cjs"), "helper", str(directory), nonce],
                                       capture_output=True, timeout=8, creationflags=subprocess.CREATE_NO_WINDOW)
            assert collision.returncode != 0 and announce.read_bytes() == raw
            current()
        def enter(selected_nonce, selected_process):
            with test.pin_helper(directory, selected_nonce, selected_process, watcher, collector.read_stable):
                pass

        rejected(lambda: enter("0" * 64, original), "announcement not for this launch")
        rejected(lambda: enter(nonce, dict(original, creationFiletime=original["creationFiletime"] + 1)),
                 "original scientific process changed")
        forged = json.loads(raw)
        forged["pid"] = os.getpid()
        announce.write_text(json.dumps(forged), encoding="utf-8")
        rejected(lambda: enter(nonce, original), "helper ancestry mismatch")
        announce.write_bytes(raw)
        def change_during_handoff():
            with test.pin_helper(directory, nonce, original, watcher, collector.read_stable):
                announce.write_bytes(raw + b" ")
        rejected(change_during_handoff, "announcement changed")
        assert facts["helperPid"] != child.pid
    finally:
        child.stdin.close()
        assert child.wait(timeout=8) == 0
    report = dict(schema="BKL046_DRIZZLE_RENDEZVOUS_WITNESS_V1", liveWindowsAncestry=True,
                  accepted=["new-owned-helper"], refused=["second-writer", "wrong-nonce",
                  "wrong-parent-creation-time", "unrelated-helper-pid", "changed-during-handoff"],
                  canonicalRegistryAccessed=False, admissionRequested=False, nativeExecutions=0,
                  scientificClosures=0)
    serialized = json.dumps(report, sort_keys=True) + "\n"
    (directory / "riepilogo.json").write_text(serialized, encoding="utf-8")
    print(serialized, end="")


if __name__ == "__main__":
    main()
