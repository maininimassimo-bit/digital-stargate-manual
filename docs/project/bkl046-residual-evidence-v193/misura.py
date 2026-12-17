"""Exercise terminal receipt gating with a real nonactivating Windows witness."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time
from types import ModuleType, SimpleNamespace

ROOT = Path(__file__).resolve().parent


def load(entry, name, execute=True):
    path = ROOT / entry["path"]
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == entry["sha256"], path
    if not execute:
        return path
    module = ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def json_bytes(value):
    return (json.dumps(value, sort_keys=True) + "\n").encode()


def scenario(folder, name, paths, modules):
    folder.mkdir()
    (folder / "output").mkdir()
    fixture = paths["window"]
    child = subprocess.Popen([sys.executable, "-I", "-B", "-S", str(fixture), str(folder), "owned"],
                             stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        ready = folder / "ready.json"
        deadline = time.monotonic() + 6
        while True:
            try:
                marker = json.loads(ready.read_bytes())
                break
            except (FileNotFoundError, json.JSONDecodeError):
                assert child.poll() is None and time.monotonic() < deadline
                time.sleep(0.02)
        original = modules["native_identity"].OriginalHandleWitness(SimpleNamespace(child=child))
        original.verify_ready({key: marker[key] for key in ("pid", "creationFiletime")})
        bound = modules["window_actions"].OwnedWindow(original)
        assert marker["windows"] == [bound.identity["hwnd"]]
        term = modules["terminale"]
        stable = modules["collector"].read_stable
        announcement = json_bytes({"fixture": "helper-ready"})
        handoff = json_bytes({"fixture": "handoff"})
        expected = dict(reservation="17d2152d-42ec-4628-a4e9-2a0c4b563cda",
                        descriptorSha256="a" * 64, bindingSha256="b" * 64,
                        childPid=child.pid, childCreationFiletime=original.identity["creationFiletime"],
                        helperPid=child.pid + 1, helperCreationFiletime="134398481352154997",
                        generation="c" * 64, helperReadySha256=term.digest(announcement),
                        handoffSha256=term.digest(handoff))
        claim = dict(schema="BKL046_HANDOFF_CONSUMED_V1", reservation=expected["reservation"],
                     helperPid=expected["helperPid"], handoffSha256=expected["handoffSha256"],
                     generation=expected["generation"])
        receipt = dict(expected, schema="BKL046_PIPE_LAYOUT_NATIVE_SMOKE_RECEIPT_V2",
                       layout=dict(bytes=12, sha256=term.digest(term.LAYOUT)), helperExitCode=0,
                       drizzleIntegrationCalls=0, scientificAcceptance=False, releaseAuthorized=False)
        if name == "foreign-receipt":
            receipt["childCreationFiletime"] = "1"
        if name == "foreign-claim":
            claim["helperPid"] += 1
        if name == "scope-changed":
            receipt["releaseAuthorized"] = True
        terminal = json_bytes(receipt)
        receipt_pin = term.digest(terminal)
        if name == "bad-terminal-digest":
            terminal += b" "
        (folder / "terminal.json").write_bytes(terminal)
        (folder / "helper-ready.json").write_bytes(announcement)
        (folder / "handoff.json").write_bytes(handoff)
        (folder / "handoff.claim.json").write_bytes(json_bytes(claim))
        layout = folder / "output/layout.f32le"
        layout.write_bytes(bytes(12) if name == "layout-changed" else term.LAYOUT)
        captures = 0

        class Window:
            def capture_bmp(self):
                nonlocal captures
                captures += 1
                data = bound.capture_bmp()
                if name == "changed-during-capture":
                    layout.write_bytes(bytes(12))
                return data

            def request_close_once(self):
                bound.request_close_once()

        def live_original():
            assert original._facts()["exited"] is False
            return "0" * 64 if name == "authority-changed" and captures else expected["generation"]

        failure = None
        try:
            term.capture_then_close(folder, expected, receipt_pin, stable, live_original, Window())
        except ValueError as error:
            failure = str(error)
        close_marker = folder / "wm-close.json"
        if name == "success":
            assert failure is None and captures == 1 and child.wait(timeout=6) == 0
            assert json.loads(close_marker.read_bytes())["hwnd"] == bound.identity["hwnd"]
            assert original._facts()["exitCode"] == 0
        else:
            assert failure == {
                "foreign-receipt": "terminal receipt binding differs", "foreign-claim": "helper claim binding differs",
                "scope-changed": "terminal receipt outside layout-only scope", "bad-terminal-digest": "terminal receipt digest changed",
                "layout-changed": "layout evidence differs", "changed-during-capture": "layout evidence differs",
                "authority-changed": "authority generation changed",
            }[name]
            assert not close_marker.exists() and child.poll() is None
            assert captures == (name in {"changed-during-capture", "authority-changed"})
        return dict(refusal=failure, captured=bool(captures), normalCloseObserved=close_marker.exists())
    finally:
        if child.poll() is None:
            (folder / "close").write_text("owned fixture cleanup", encoding="utf-8")
            assert child.wait(timeout=8) == 0


def main():
    spec = json.loads((ROOT / "protocollo.json").read_bytes())
    pins = spec["pins"]
    modules = {name: load(pins[name], name) for name in
               ("binding", "collector", "native_identity", "window_identity", "window_actions", "terminale")}
    paths = {"window": load(pins["window"], "window", execute=False)}
    output = Path(sys.argv[1])
    assert output.parent == ROOT and output.name in {"prova", "replay"}
    output.mkdir()
    rows = {name: scenario(ROOT / ("fixture-" + output.name + "-" + name), name, paths, modules) for name in spec["scenarios"]}
    result = dict(schema="BKL046_DRIZZLE_TERMINAL_WINDOW_ISOLATED_V1", scenarios=rows,
                  realWindowsWitness=True, terminalFixture=True, authoritySimulated=True,
                  nativeExecutions=0, admissionRequested=False, scientificClosures=0)
    (output / "riepilogo.json").write_bytes(json_bytes(result))
    print(json_bytes(result).decode().strip())


if __name__ == "__main__":
    main()
