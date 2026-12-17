"""Retire the verified probe and place the staged bootstrap without overwrites."""
import ctypes as ct
from ctypes import wintypes as w
from pathlib import Path
import re
import stat


CONTROL = "DSG-MARS-PJSR-1719-Control"
ATTEMPT = re.compile(r"[a-f0-9]{32}")
kernel = ct.WinDLL("kernel32", use_last_error=True)
kernel.MoveFileExW.argtypes = [w.LPCWSTR, w.LPCWSTR, w.DWORD]
kernel.MoveFileExW.restype = w.BOOL


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def identity(path):
    item = path.lstat()
    need(stat.S_ISDIR(item.st_mode) and not item.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
         "PJSR_TREE_NOT_PLAIN_DIRECTORY")
    return (item.st_dev, item.st_ino, item.st_birthtime_ns)


def absent(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return True
    return False


def rename(source, destination):
    if not kernel.MoveFileExW(str(source), str(destination), 8):  # WRITE_THROUGH, no replacement or copy
        raise ct.WinError(ct.get_last_error())


def exchange_tree(parent, attempt, *, parent_id, original_id, candidate_id, require_disabled, verify_intent):
    """Call under the protected transition lock, with the parent held against rename.

    There is no automatic rollback. After a partial exchange, the retired probe,
    staging directory and existing destination are left for authoritative readback.
    """
    parent = Path(parent)
    need(parent.is_absolute() and parent.resolve(strict=True) == parent
         and ATTEMPT.fullmatch(attempt), "PJSR_TREE_SCOPE")
    for ancestor in parent.parents:
        identity(ancestor)
    live = parent / CONTROL
    staged = parent / f"{CONTROL}.stage-{attempt}"
    retired = parent / f"{CONTROL}.probe-{attempt}"
    need(parent_id[0] == original_id[0] == candidate_id[0] and original_id != candidate_id,
         "PJSR_TREE_DEVICE_OR_IDENTITY")

    verify_intent()
    require_disabled()
    need(identity(parent) == parent_id and identity(live) == original_id
         and identity(staged) == candidate_id and absent(retired), "PJSR_TREE_INITIAL_STATE")
    rename(live, retired)

    verify_intent()
    require_disabled()
    need(identity(parent) == parent_id and identity(retired) == original_id
         and identity(staged) == candidate_id and absent(live), "PJSR_TREE_BETWEEN_RENAMES")
    rename(staged, live)

    need(identity(parent) == parent_id and identity(retired) == original_id
         and identity(live) == candidate_id and absent(staged), "PJSR_TREE_FINAL_STATE")
    require_disabled()
    verify_intent()
    return retired

