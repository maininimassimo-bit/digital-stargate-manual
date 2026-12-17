"""Consume the already verified one-shot permit without replacing a destination."""
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import sys


def main(folder):
    root = Path(folder).resolve(strict=True)
    workspace = Path(os.environ["LOCALAPPDATA"]).resolve(strict=True)
    if root.parent != workspace or root.drive.upper() != "C:" or not root.name.startswith("rq-anchor-"):
        raise ValueError("Require the isolated local fixture directory")
    move = ctypes.WinDLL("kernel32", use_last_error=True).MoveFileExW
    move.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD]
    move.restype = wintypes.BOOL
    if not move(str(root / "permit-ready.json"), str(root / "permit-spent.json"), 8):
        raise ctypes.WinError(ctypes.get_last_error())


if __name__ == "__main__":
    main(sys.argv[1])
