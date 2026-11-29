"""One-shot launch intent for the process started by the retained parent."""
from hashlib import sha256
import json
import os
import re
import stat

from owned_window import require

LIMITS = {"native.js": 131072, "bridge-entry.cjs": 32768, "bridge-descriptor.json": 16384}
LINK = ("requestId", "reservation", "subjectSha256", "admissionBindingSha256")
HEX = re.compile(r"[a-f0-9]{64}")


def validate_startup(root, binding, pin, *, claim):
    require(root.is_absolute() and root.resolve(strict=True) == root
            and root.name == binding["requestId"] and type(pin) is str and HEX.fullmatch(pin),
            "IGAPS_STARTUP_INTENT_PATH")
    require(not {"ticket.json", "ticket.ready"} & {file.name for file in root.iterdir()},
            "IGAPS_STARTUP_TICKET_PREEXISTS")
    raw = read_exact(root / "startup-intent.json", 4096)
    require(digest(raw) == pin, "IGAPS_STARTUP_INTENT_PIN")
    intent = json.loads(raw)
    require(set(intent) == {"schema", *LINK, "files"}
            and intent["schema"] == "BKL046_IGAPS_STARTUP_INTENT_V1"
            and all(intent.get(key) == binding[key] for key in LINK)
            and set(intent["files"]) == LIMITS.keys(), "IGAPS_STARTUP_INTENT_BINDING")
    for name, size in LIMITS.items():
        require(digest(read_exact(root / name, size)) == intent["files"][name],
                "IGAPS_STARTUP_SOURCE_CHANGED")
    claim_path = root / "startup-launch-claim.json"
    if claim:
        with claim_path.open("xb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    require(read_exact(claim_path, 4096) == raw, "IGAPS_STARTUP_CLAIM_CHANGED")
    return root / "native.js"


def digest(raw):
    return sha256(raw).hexdigest()


def read_exact(file,maximum):
    for component in (*reversed(file.parents),file):
        require(not component.lstat().st_file_attributes&0x400,"IGAPS_WIN32_REPARSE_PATH")
    first=file.lstat()
    require(stat.S_ISREG(first.st_mode) and first.st_nlink==1 and 0<first.st_size<=maximum,
            "IGAPS_WIN32_FILE_TYPE_OR_SIZE")
    fields=("st_dev","st_ino","st_size","st_mtime_ns","st_birthtime_ns","st_nlink")
    def same(info):
        return all(getattr(first,k)==getattr(info,k) for k in fields)
    with file.open("rb") as stream:
        require(same(os.fstat(stream.fileno())),"IGAPS_WIN32_FILE_MOVED")
        raw=stream.read(maximum+1)
        require(len(raw)==first.st_size and same(os.fstat(stream.fileno())),"IGAPS_WIN32_FILE_CHANGED")
    require(same(file.lstat()),"IGAPS_WIN32_FILE_CHANGED")
    return raw


