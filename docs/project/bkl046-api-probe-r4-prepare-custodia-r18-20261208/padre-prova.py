"""Run the pinned bootstrap and original parent protocol against a scratch lease."""
import hashlib
import json
import os
from pathlib import Path, WindowsPath
import stat
import sys


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def main():
    scratch_arg, entry, *argv = sys.argv[1:]
    scratch = Path(scratch_arg).resolve(strict=True)
    work = Path("O:/dsg-shared-runtime-v3")
    require(scratch.parent == work and scratch.name.startswith("DSG-custody-"),
            "Unexpected scratch containment")
    require(not scratch.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT, "Scratch reparse point")
    state = scratch / "state"
    require(state.is_dir() and state.resolve(strict=True) == state, "Unexpected scratch state")
    installed_common = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
    installed_state = installed_common / "state"
    require(len(argv) == 4 and len(entry) < 10000 and
            hashlib.sha256(entry.encode("ascii")).hexdigest() == os.environ["DSG_FIXTURE_ENTRY_SHA256"],
            "Unexpected entry bytes")

    def isolate(event, args):
        if event in ("subprocess.Popen", "os.startfile", "os.system", "os.exec", "os.spawn"):
            raise RuntimeError("PROCESS_START_OUTSIDE_PREPARE")
        if event == "open" and isinstance(args[0], (str, bytes)):
            leaf = Path(os.fsdecode(args[0]))
            require(not leaf.is_relative_to(installed_state), "CANONICAL_REGISTRY_READ_FORBIDDEN")

    sys.addaudithook(isolate)

    class ScratchRoutingPath(WindowsPath):
        def __truediv__(self, value):
            relative = Path(value)
            if relative.parts and relative.parts[0] == "state":
                return state.joinpath(*relative.parts[1:])
            return super().__truediv__(value)

    def intercept(frame, event, _):
        if event != "call" or frame.f_code.co_name != "run_parent" or frame.f_globals.get("__name__") != (
            "tools.scientific_transients.probe_parent_run"
        ):
            return
        sys.settrace(None)
        from tools.scientific_transients import probe_own_admission as own, probe_parent_factory as factory
        require(own.ROOT == installed_state and factory.COMMON == installed_common and factory.W == work,
                "Unexpected installed module route")
        original_read = own.read_local_coordinator_file

        def read_routed(path, root, *, limit, reservation_id=None, source_pin=None):
            leaf, root = Path(path), Path(root)
            if root == installed_common:
                # The exact Windows API reader still authenticates the five installed static sources.
                try:
                    own.ROOT = installed_state
                    return original_read(leaf, root, limit=limit, reservation_id=reservation_id,
                                         source_pin=source_pin)
                finally:
                    own.ROOT = state
            allowed = {"active.json"}
            if reservation_id is not None:
                require(own.reservation(reservation_id), "Invalid fixture reservation")
                allowed.update({reservation_id + "-acquired.json", reservation_id + "-original.json"})
            require(root == state and leaf.parent == state and leaf.name in allowed and
                    limit == 4096 and source_pin is None, "Unexpected scratch read")
            before = leaf.lstat()
            require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and
                    not before.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT and
                    before.st_size <= limit, "Unexpected scratch record type")
            with leaf.open("rb") as stream:
                raw = stream.read(limit + 1)
                handle_info = os.fstat(stream.fileno())
            after = leaf.lstat()
            # The stock handle comparison uses these seven fields. FixedOwnBindingReader
            # independently checks its original nine fields before and after each named read.
            fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_birthtime_ns",
                      "st_nlink", "st_file_attributes")
            changed = [field for field in fields
                       if len({getattr(info, field) for info in (before, handle_info, after)}) != 1]
            require(not changed and len(raw) == before.st_size,
                    "Scratch record changed: " + ",".join(changed))
            return raw

        own.ROOT = state
        own.read_local_coordinator_file = read_routed
        factory.COMMON = ScratchRoutingPath(installed_common)
        factory.W = scratch

    sys.settrace(intercept)
    sys.argv = ["-c", *argv]
    exec(compile(entry, "<pinned bootstrap entry>", "exec"), {"__name__": "__main__"})


if __name__ == "__main__":
    main()
