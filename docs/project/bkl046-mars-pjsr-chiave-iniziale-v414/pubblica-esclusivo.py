"""Commit a flushed bootstrap file without replacing an existing final name."""
import ctypes as ct
from ctypes import wintypes as w
from pathlib import Path
import re
import sys


def main():
    source, target = (Path(arg) for arg in sys.argv[1:])
    if (source.parent != target.parent or not source.is_absolute()
            or target.name != "bootstrap.dpapi.json"
            or not re.fullmatch(r"\.sealed-[a-f0-9]{32}\.tmp", source.name)):
        raise ValueError("PJSR_BOOTSTRAP_MOVE_SCOPE")
    native = ct.WinDLL("kernel32", use_last_error=True).MoveFileExW
    native.argtypes = [w.LPCWSTR, w.LPCWSTR, w.DWORD]
    native.restype = w.BOOL
    if native(str(source), str(target), 8):  # WRITE_THROUGH, no REPLACE_EXISTING
        return 0
    code = ct.get_last_error()
    if code in {80, 183}:
        return 10
    raise ct.WinError(code)


if __name__ == "__main__":
    raise SystemExit(main())
