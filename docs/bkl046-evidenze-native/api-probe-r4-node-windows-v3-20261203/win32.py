"""Run the pinned guardian on local scratch, or query one live process birth time."""

import ctypes
from ctypes import wintypes
from hashlib import sha256
from pathlib import Path
import sys
import tempfile
from types import ModuleType


SOURCE = Path(r"K:\DigitalStarGate\pixinsight-coordination-20261114-r1\coordinator.py")
PIN = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
PARENT_ROOT = Path("O:/dsg-shared-runtime-v3/calibration-api-probe-integration-20261117-r1/"
                   "vm-dsg-shared-candidata-v16-d0de045ea93d293e8e3f517f8fb3b73b/"
                   "project/tools/scientific_transients")
PARENT_PINS = {
    "probe_parent_run": "8040513f4aff41ea013ad90afa80486377d50342a07af2f0978167681e18b11c",
    "probe_transport": "ec96fe220b1aa5b84a4b29be91a60a1ab3f1a43b4040e6752d1b45e326ec5828",
    "probe_runtime_bridge": "e06bc7eef2616b840eb39e841bf2af5e9e9a3926c679cd256a7a86725f074165",
}


def get_stamp(pid):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    kernel.GetProcessTimes.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        times = [wintypes.FILETIME() for _ in range(4)]
        if not kernel.GetProcessTimes(handle, *(ctypes.byref(t) for t in times)):
            raise ctypes.WinError(ctypes.get_last_error())
        return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
    finally:
        kernel.CloseHandle(handle)


def guardian(folder, operation):
    state = Path(folder).resolve(strict=True)
    if (state.parent.parent != Path(tempfile.gettempdir()).resolve()
            or not state.parent.name.startswith("BKL046-API-R4-combined-")
            or state.name not in ("success", "wrongStamp", "parentMissing", "parentNonzero",
                                  "wireSuccess", "wireEarlyExit")
            or any(state.iterdir())):
        raise ValueError("Replica directory is not an empty local fixture")
    raw = SOURCE.read_bytes()
    if sha256(raw).hexdigest() != PIN:
        raise ValueError("Installed coordinator differs")
    namespace = {"__name__": "r4_fixture"}
    exec(compile(raw, str(SOURCE), "exec"), namespace)
    return namespace["serve"]("BKL-051", operation, state, namespace["scan_pixinsight"])


class FixtureSession:
    def __init__(self, scope):
        self.scope = scope
        self.state = "AWAIT_PREPARE"

    def status(self):
        return {"state": self.state, "normalParentZeroEligible": self.state == "COMPLETED_FILES_RELEASED"}

    def prepare_once(self):
        if self.state != "AWAIT_PREPARE":
            raise RuntimeError("Unexpected fixture preparation")
        self.state = "PREPARED_FIXTURE"
        return self.status()

    def release_files_once(self):
        if self.state != "PREPARED_FIXTURE":
            raise RuntimeError("Unexpected fixture release")
        self.state = "COMPLETED_FILES_RELEASED"
        return self.status()

    def _fail(self, error):
        self.state = "HOLD"

    def excluded(self, *args):
        raise RuntimeError("Native action excluded from fixture")

    start_once = observe_original = read_probe_once = retain_once = owned_ui_context = excluded
    accept_ui_review = finalize_after_original_exit = supply_terminal_observation = excluded


class FixtureFactory:
    def create_once(self, scope):
        session = FixtureSession(scope)
        return {"session": session, "providers": session}


class FixtureRetainer:
    handlers_armed = True

    def raise_if_requested(self):
        pass

    def retain_forever(self, error):
        print(str(error), file=sys.stderr, flush=True)
        raise SystemExit(73)


def wire_parent():
    modules = {}
    for name, pin in PARENT_PINS.items():
        path = PARENT_ROOT / (name + ".py")
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != pin:
            raise ValueError(f"Installed parent component differs: {name}")
        module = ModuleType(name)
        exec(compile(raw, str(path), "exec"), module.__dict__)
        modules[name] = module
    parent_module = modules["probe_parent_run"]
    parent_module.publish_launch_identity()
    owner = parent_module.ParentRunOwner(FixtureFactory(), FixtureRetainer(), sys.stdin.buffer.raw,
                                        sys.stdout.buffer, wire=modules["probe_transport"],
                                        runtime=modules["probe_runtime_bridge"])
    return owner.run_once()


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    if mode == "stamp" and len(args) == 1:
        print(get_stamp(int(args[0])))
    elif mode == "guardian" and len(args) == 2:
        sys.exit(guardian(*args))
    elif mode == "wire-parent" and not args:
        sys.exit(wire_parent())
    else:
        raise ValueError("Unexpected helper arguments")
