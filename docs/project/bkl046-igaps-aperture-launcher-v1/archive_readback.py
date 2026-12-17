"""Verify permanent copies independently of the launcher FINISH claims."""
from pathlib import Path
from hashlib import sha256
import json
from io import BytesIO
from zipfile import ZIP_STORED, ZipFile
from terminal_contract import SEAL_LIMIT, SEAL_NAME, verify_seal
import re
import stat

ROLES = {"H_PHYSICAL", "K_HOSTED_VM"}
MOUNTS = {
    "H_PHYSICAL": Path("//172.30.246.1/DSG-H-Codex$/coordinatore-r4-bkl046"),
    "K_HOSTED_VM": Path("O:/"),
}
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
HEX = re.compile(r"[0-9a-f]{64}")
FIELDS = {"schema", "requestId", "reservation", "archive", "archiveSha256", "archiveBytes",
          "contextSha256", "envelopeSha256", "ticketSha256"}
MAX_ARCHIVE = 48 * 1024 * 1024


def need(value, error):
    if not value:
        raise ValueError(error)


def valid_ids(binding):
    return all(isinstance(binding.get(key), str) and UUID.fullmatch(binding[key])
               for key in ("requestId", "reservation"))


def root_id(path):
    need(path.is_absolute() and path.resolve(strict=True) == path,
         "IGAPS_ARCHIVE_CANONICAL_ROOT")
    info = path.lstat()
    need(stat.S_ISDIR(info.st_mode) and not info.st_file_attributes & 0x400,
         "IGAPS_ARCHIVE_ROOT_TYPE")
    return tuple(str(getattr(info, key)) for key in ("st_dev", "st_ino", "st_birthtime_ns"))


class PermanentReadback:
    def __init__(self, roots, read, decode):
        need(isinstance(roots, dict) and set(roots) == ROLES, "IGAPS_ARCHIVE_ROLES")
        self._roots = {}
        for role, specification in roots.items():
            path = Path(specification["path"])
            mount = MOUNTS[role]
            need(path != mount and path.is_relative_to(mount), "IGAPS_ARCHIVE_OUTSIDE_VOLUME")
            identity = tuple(specification["identity"])
            need(root_id(path) == identity, "IGAPS_ARCHIVE_ROOT_PIN")
            self._roots[role] = (path, identity)
        need(len({identity[0] for _, identity in self._roots.values()}) == 2,
             "IGAPS_ARCHIVE_SHARED_DEVICE")
        self._read = read
        self._decode = decode

    def __call__(self, binding, claim, observed_context):
        need(valid_ids(binding), "IGAPS_ARCHIVE_IDS")
        request, reservation = (binding[key] for key in ("requestId", "reservation"))
        need(observed_context["requestId"] == request and observed_context["reservation"] == reservation,
             "IGAPS_ARCHIVE_TERMINAL_SCOPE")
        context_bytes = json.dumps(observed_context,separators=(",",":")).encode("ascii")
        need(sha256(context_bytes).hexdigest() == claim["contextSha256"], "IGAPS_ARCHIVE_TERMINAL_CONTEXT_PIN")
        stem = f"{request}-{reservation}"
        archive = stem + ".zip"
        expected_receipt = None
        for path, identity in self._roots.values():
            need(root_id(path) == identity, "IGAPS_ARCHIVE_ROOT_CHANGED")
            raw = self._read(path / (stem + ".receipt.json"), claim["receiptSha256"], 8192)
            receipt = self._decode(raw)
            need(set(receipt) == FIELDS
                 and receipt["schema"] == "BKL046_IGAPS_PERMANENT_ARCHIVE_V1"
                 and receipt["requestId"] == request and receipt["reservation"] == reservation
                 and receipt["archive"] == archive
                 and receipt["contextSha256"] == claim["contextSha256"]
                 and receipt["archiveSha256"] == claim["archiveSha256"]
                 and type(receipt["archiveBytes"]) is int
                 and 0 < receipt["archiveBytes"] <= MAX_ARCHIVE
                 and all(isinstance(receipt[key], str) and HEX.fullmatch(receipt[key])
                         for key in ("contextSha256", "envelopeSha256", "ticketSha256")),
                 "IGAPS_ARCHIVE_RECEIPT_BINDING")
            content = self._read(path / archive, claim["archiveSha256"], MAX_ARCHIVE)
            need(len(content) == receipt["archiveBytes"], "IGAPS_ARCHIVE_SIZE")
            with ZipFile(BytesIO(content)) as opened:
                names = opened.namelist()
                need(len(names) == 564 and len(set(names)) == 564 and SEAL_NAME in names,
                     "IGAPS_ARCHIVE_TERMINAL_SET")
                item = opened.getinfo(SEAL_NAME)
                need(0 < item.file_size <= SEAL_LIMIT and item.compress_type == ZIP_STORED
                     and item.compress_size == item.file_size, "IGAPS_ARCHIVE_TERMINAL_SIZE")
                seal = verify_seal(opened.read(item), observed_context)
                need(set(names) == {SEAL_NAME, "binding.json",
                     *(row["id"] + ".json" for row in seal["cases"])}, "IGAPS_ARCHIVE_TERMINAL_SET")
            need(expected_receipt is None or expected_receipt == raw, "IGAPS_ARCHIVE_RECEIPT_SPLIT")
            expected_receipt = raw
        for path, identity in self._roots.values():
            need(root_id(path) == identity, "IGAPS_ARCHIVE_ROOT_CHANGED")
        return {"archiveSha256": claim["archiveSha256"], "receiptSha256": claim["receiptSha256"],
                "copiesVerified": 2}
