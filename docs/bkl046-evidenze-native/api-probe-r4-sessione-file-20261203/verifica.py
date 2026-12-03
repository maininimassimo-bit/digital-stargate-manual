"""Verify the pinned API-probe states with real Windows witness handles and source locks."""

import argparse
import ast
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile


ROOT = Path("O:/dsg-shared-runtime-v3")
PACKAGE = ROOT / ("calibration-api-probe-integration-20261117-r1/"
                  "vm-dsg-shared-candidata-v16-d0de045ea93d293e8e3f517f8fb3b73b/project")
COMMON = ROOT / "calibration-pair-operation-design-20261115-r3/project"
TOOLS = "tools/scientific_transients/"
PINS = {
    "probe_session.py": "e85f78f4fe300e8bcbb4cc3909bfe46314aaafe66b381e0c6a35acd730c35f2d",
    "native_read_locks.py": "e87c2880ef4f089da9da8709c23080fc7a495746be3f429840193c6dfc393bca",
    "native_held_process.py": "4ec60b1fc2203624871a0492d6b88dc74090cec4735d722e8d46df7146b3462c",
    "local_registry.py": "ca73d90a4039edac4f60fed12d08bd361baefbc3efe45e2520cccaf2fcc674f6",
    "broker.py": "704e65f75ff65049046c31cbd99073ece665aa4bf529d47cf507c9615abeced4",
}
SCOPE = {"operationRef": "1" * 32, "sessionNonce": "2" * 32,
         "planSha256": "3" * 64, "implementationSha256": "4" * 64}


def load(path, imports=None, definitions=None):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != PINS[path.name]:
        raise ValueError(f"Unverified module: {path.name}")
    tree = ast.parse(raw, filename=str(path))
    if definitions is not None:
        tree.body = [node for node in tree.body if getattr(node, "name", None) in definitions]
        if {node.name for node in tree.body} != set(definitions):
            raise ValueError("Pinned dependency shape changed")
    elif imports is not None:
        project = [node for node in tree.body if isinstance(node, ast.ImportFrom)
                   and node.module and node.module.startswith("tools.")]
        if {name.name for node in project for name in node.names} != set(imports):
            raise ValueError("Pinned project's imports changed")
        tree.body = [node for node in tree.body if node not in project]
    symbols = {"__name__": "pinned_fixture", **(imports or {})}
    exec(compile(tree, str(path), "exec"), symbols)
    return symbols


def components():
    broker = load(COMMON / "tools/pixinsight/local_pilot/broker.py", definitions=("require", "ProtocolError"))
    require = broker["require"]
    registry = load(COMMON / (TOOLS + "local_registry.py"), definitions=("safe_path",),
                    imports={"require": require, "Path": Path, "os": os, "stat": stat})
    locks = load(COMMON / (TOOLS + "native_read_locks.py"), imports={"require": require,
                                                                   "safe_path": registry["safe_path"]})
    held = load(COMMON / (TOOLS + "native_held_process.py"), imports={"require": require})
    return locks["NativeReadLocks"], held["HeldNativeProcess"]


class FixtureProviders:
    def __init__(self, path, exit_code, bad_hash):
        self.path = path
        self.exit_code = exit_code
        self.bad_hash = bad_hash
        self.process = None
        self.release_count = 0

    def require_running(self):
        pass

    check = require_running

    def verify_scope(self, _stage, scope):
        assert scope == SCOPE

    def prepare_once(self, _scope, _budget):
        raw = self.path.read_bytes()
        pin = "f"*64 if self.bad_hash else sha256(raw).hexdigest()
        return {"executable": sys.executable, "entry": "STDIN_WITNESS", "work": str(self.path.parent),
                "lockRows": [{"path": self.path.as_posix(), "sha256": pin, "byteLength": len(raw)}],
                "entryPin": {"fixture": True}, "sourceProof": {"fixture": True}}

    def spawn(self, executable, entry, work):
        assert executable == sys.executable and entry == "STDIN_WITNESS"
        assert Path(work) == self.path.parent and self.process is None
        code = "import sys; sys.stdin.buffer.read(); sys.exit(int(sys.argv[1]))"
        self.process = subprocess.Popen([executable, "-I", "-B", "-S", "-c", code, str(self.exit_code)],
                                        stdin=subprocess.PIPE, cwd=work, creationflags=subprocess.CREATE_NO_WINDOW)
        return self.process

    def observe_original(self, process, held):
        assert process is self.process
        result = held.observe()
        result["state"] = {"HELD_RUNNING": "ORIGINAL_HANDLE_RUNNING",
                           "HELD_EXITED": "ORIGINAL_HANDLE_EXIT_OBSERVED"}[result["processObservation"]]
        return result

    def write_event(self, name, _value):
        return name

    def read_probe(self, *_):
        return {"fixture": True}

    def validate_probe(self, observation, scope):
        assert scope == SCOPE and observation == {"fixture": True}
        return {"state": "PROBE_PASSED", "outcome": "SUCCESS", "observationPin": {"fixture": True}}

    def retain_before_close(self, *_):
        return {"retainedFixture": True}

    def verify_retained(self, retained):
        assert retained == {"retainedFixture": True}

    def validate_ui_review(self, raw, *_):
        assert raw == b"fixture review"
        return {"reviewFixture": True}

    def validate_ui_close(self, raw, review, observed, *_):
        assert raw == b"fixture close" and review == {"reviewFixture": True} and observed["exitCode"] == 0
        return {"closeFixture": True}

    def finalize_after_exit(self, *_):
        return {"finalFixture": True}

    def release_files(self, retained, final):
        self.verify_retained(retained)
        assert final == {"finalFixture": True}
        self.release_count += 1

    def owned_ui_context(self, *_):
        raise RuntimeError("UI excluded from fixture")


def write_access(path):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32,
                                   ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
    kernel.CreateFileW.restype = ctypes.c_void_p
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel.CreateFileW(str(path), 0x40000000, 7, None, 3, 0, None)
    if handle == ctypes.c_void_p(-1).value:
        return ctypes.get_last_error()
    kernel.CloseHandle(handle)
    return 0


def trial(root, module, locks, held, name):
    path = root / (name + ".bin")
    raw = b"BKL-046 offline input fixture\n"
    with path.open("xb") as stream:
        stream.write(raw)
    provider = FixtureProviders(path, 37 if name == "nonzero" else 0, name == "badHash")
    callbacks = {label: getattr(provider, label) for label in module["PROVIDER_NAMES"]}
    session = module["ApiProbeSession"](SCOPE, budget=provider, providers=callbacks,
                                       components={"spawn_native": provider.spawn, "HeldNativeProcess": held,
                                                   "NativeReadLocks": locks})
    assert write_access(path) == 0
    try:
        if name == "badHash":
            try:
                session.prepare_once()
            except Exception as error:
                assert "READ_LOCK_HASH" in str(error)
            else:
                raise AssertionError("Invalid source hash accepted")
            assert session.state == "HOLD" and provider.process is None and write_access(path) == 0
            return {"name": name, "badHashRejectedBeforeSpawn": True, "failedConstructionClosedHandle": True}
        assert session.prepare_once()["state"] == "PREPARED"
        assert write_access(path) == 32
        assert session.start_once()["state"] == "RUNNING"
        assert session.native_identity["nativeProcessId"] == str(provider.process.pid)
        assert session.read_probe_once()["state"] == "PROBE_PASSED"
        assert session.retain_once()["state"] == "RETAINED"
        assert session.accept_ui_review(b"fixture review")["state"] == "NORMAL_UI_CLOSE_ARMED"
        assert session.finalize_after_original_exit(b"fixture close")["state"] == "WAIT_SAME_ORIGINAL_NATIVE_EXIT"
        provider.process.stdin.close()
        assert provider.process.wait(timeout=10) == provider.exit_code
        assert write_access(path) == 32
        if name == "nonzero":
            try:
                session.finalize_after_original_exit(b"fixture close")
            except ValueError as error:
                assert str(error) == "API_PROBE_ORIGINAL_ZERO_EXIT_REQUIRED"
            else:
                raise AssertionError("Failed witness permitted completion")
            assert session.state == "HOLD" and provider.release_count == 0 and write_access(path) == 32
            return {"name": name, "realExitObserved": 37, "fileLockRetained": True, "sessionReleaseCalls": 0}
        assert session.finalize_after_original_exit(b"fixture close")["state"] == "CLOSED_RETAINED_LOCKS_HELD"
        assert write_access(path) == 32
        result = session.release_files_once()
        assert result["state"] == "COMPLETED_FILES_RELEASED" and result["normalParentZeroEligible"] is True
        assert provider.release_count == 1 and write_access(path) == 0 and path.read_bytes() == raw
        return {"name": name, "realExitObserved": 0, "writeDeniedUntilFormalRelease": True,
                "writeAllowedAfterRelease": True, "originalBytesUnchanged": True}
    finally:
        if provider.process is not None:
            provider.process.stdin.close()
            provider.process.wait(timeout=10)
        if session.source_locks is not None:
            session.source_locks.release()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    module = load(PACKAGE / (TOOLS + "probe_session.py"))
    lock_class, held_class = components()
    with tempfile.TemporaryDirectory(prefix="bkl046-api-session-") as directory:
        results = [trial(Path(directory).resolve(), module, lock_class, held_class, name)
                   for name in ("success", "nonzero", "badHash")]
    report = {"schema": "BKL046_API_PROBE_SESSION_REAL_HANDLES_V1", "cases": results,
              "pinnedInstalledComponents": PINS, "scientificAndUiProvidersSimulated": True,
              "canonicalAdmission": False, "pixInsightStarted": False, "scientificClosures": 0}
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
