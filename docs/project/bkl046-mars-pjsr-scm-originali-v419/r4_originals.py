"""Verify retained records and read-only rights without exercising modifying access."""
from hashlib import sha256
import os
from pathlib import Path
import re
import stat


DIR_RIGHTS = ("addFile", "addDirectory", "deleteChild", "writeEa", "writeAttributes",
              "delete", "writeDac", "writeOwner")
FILE_RIGHTS = {"addFile": 2, "append": 4, "writeEa": 16, "writeAttributes": 256,
               "delete": 65536, "writeDac": 262144, "writeOwner": 524288}
DIR_ROLES = ("state", "coordinatorRoot", "projectRoot", "volumeRoot")
HEX = re.compile(r"[a-f0-9]{64}")
RESERVATION = "4cbfc473-7bd6-4314-a58c-92728127a9e8"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def state_identity(state):
    row = state.lstat()
    need(stat.S_ISDIR(row.st_mode) and not row.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
         and state.resolve(strict=True) == state, "PJSR_ORIGINALS_DIRECTORY")
    return ":".join(map(str, (row.st_dev, row.st_ino, row.st_birthtime_ns)))


def pinned_record(path, pin, identity):
    before = identity(path.lstat())
    with path.open("rb") as stream:
        need(before == identity(os.fstat(stream.fileno())), "PJSR_ORIGINALS_RECORD_DRIFT")
        data = stream.read(8193)
        need(len(data) == before[2] and before == identity(os.fstat(stream.fileno()))
             == identity(path.lstat()), "PJSR_ORIGINALS_RECORD_DRIFT")
    need(sha256(data).hexdigest() == pin, "PJSR_ORIGINALS_RECORD_PIN")
    return before


def absent(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return
    raise ValueError("PJSR_ORIGINALS_RELEASE_PRESENT")


def provenance(access, policy):
    state = access["STATE"]
    need(isinstance(state, Path) and policy["reservation"] == RESERVATION, "PJSR_ORIGINALS_SCOPE")
    names = {
        "active.json": policy["activeSha256"],
        RESERVATION + "-acquired.json": policy["acquiredSha256"],
        RESERVATION + "-original.json": policy["originalSha256"],
    }
    need(all(isinstance(pin, str) and HEX.fullmatch(pin) for pin in names.values())
         and names["active.json"] == names[RESERVATION + "-acquired.json"],
         "PJSR_ORIGINALS_POLICY")
    released = state / (RESERVATION + "-released.json")
    expected = policy["registryDirectoryIdentity"]

    def snapshot():
        need(state_identity(state) == expected, "PJSR_ORIGINALS_DIRECTORY_PIN")
        absent(released)
        files = {name: pinned_record(state / name, pin, access["record_identity"]) for name, pin in names.items()}
        absent(released)
        need(state_identity(state) == expected, "PJSR_ORIGINALS_DIRECTORY_DRIFT")
        return files

    before = snapshot()
    common = access["probe_matrix"](state)
    required = {role: set(DIR_RIGHTS) for role in DIR_ROLES}
    required.update({role: set(FILE_RIGHTS) for role in ("host.lock", "active.json")})
    need(set(common) == set(required) and all(set(common[role]) == keys for role, keys in required.items()),
         "PJSR_ORIGINALS_RIGHTS_SHAPE")
    originals = {name: {right: access["access_code"](state / name, mask) for right, mask in FILE_RIGHTS.items()}
                 for name in names if name != "active.json"}
    all_codes = [code for checks in (common, originals) for rights in checks.values() for code in rights.values()]
    need(len(all_codes) == 60 and all(type(code) is int and code == 5 for code in all_codes),
         "PJSR_ORIGINALS_WRITE_RIGHTS")
    need(snapshot() == before, "PJSR_ORIGINALS_SNAPSHOT_DRIFT")
    return {"reservation": RESERVATION, "verifiedSha256": names, "releaseAbsent": True,
            "writeRightsDenied": 60, "recordIdentities": before}
