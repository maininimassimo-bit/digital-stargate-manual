"""Verify the sealed bootstrap payload before making it eligible for SCM Demand."""
from hashlib import file_digest, sha256
import json
from pathlib import Path, PureWindowsPath
import re
import stat


PIN = re.compile(r"[0-9a-f]{64}")
PART = re.compile(r"[A-Za-z0-9_.+-]+")
CONTROL = PureWindowsPath(r"C:\Program Files\DSG-MARS-PJSR-1719-Control")
SID = "S-1-5-80-623455025-3015614041-2324537614-2483259741-915180139"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def no_duplicates(pairs):
    row = {}
    for key, value in pairs:
        need(key not in row, "PAYLOAD_JSON_DUPLICATE")
        row[key] = value
    return row


def decode(raw):
    return json.loads(raw, object_pairs_hook=no_duplicates)


def relative(name):
    parts = name.split("/")
    need(all(PART.fullmatch(part) and not part.endswith(".")
             and not PureWindowsPath(part).is_reserved() for part in parts), "PAYLOAD_PATH")
    return parts


def manifest_rows(raw, manifest_pin, config_pin):
    need(PIN.fullmatch(manifest_pin) and sha256(raw).hexdigest() == manifest_pin, "PAYLOAD_MANIFEST_PIN")
    manifest = decode(raw)
    need(manifest["schema"] == "BKL046_MARS_PJSR_BOOTSTRAP_REVIEW_PACKAGE_V2"
         and manifest["serviceName"] == "DSGMarsPjsrIssuer" and manifest["serviceSid"] == SID
         and manifest["startDuringDeployment"] is False
         and PureWindowsPath(manifest["targetControlPath"]) == CONTROL
         and manifest["output"] == "bootstrap-output"
         and PIN.fullmatch(config_pin) and manifest["configurationSha256"] == config_pin, "PAYLOAD_MANIFEST")
    files = {}
    folded = {}
    directories = {"", OUTPUT}
    for record in manifest["files"]:
        name = record["path"]
        parts = relative(name)
        for index in range(1, len(parts) + 1):
            prefix = "/".join(parts[:index])
            need(folded.setdefault(prefix.casefold(), prefix) == prefix, "PAYLOAD_CASE_COLLISION")
            if index < len(parts):
                directories.add(prefix)
        need(name not in files and type(record["bytes"]) is int and record["bytes"] >= 0
             and PIN.fullmatch(record["sha256"]), "PAYLOAD_RECORD")
        files[name] = (record["bytes"], record["sha256"])
    need(files.keys().isdisjoint(directories) and len(files) == 804, "PAYLOAD_INVENTORY")
    return files, directories


def metadata(path, is_dir):
    info = path.lstat()
    kind = stat.S_ISDIR if is_dir else stat.S_ISREG
    need(kind(info.st_mode) and not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
         "PAYLOAD_REPARSE_OR_TYPE " + str(path))
    need(is_dir or info.st_nlink == 1, "PAYLOAD_HARDLINK " + str(path))
    return (info.st_dev, info.st_ino, info.st_birthtime_ns, info.st_mtime_ns, info.st_size, info.st_nlink)


def inventory(root, files, directories):
    entries = {}
    pending = [""]
    while pending:
        parent = pending.pop()
        folder = root / parent
        entries[parent] = metadata(folder, True)
        for path in folder.iterdir():
            name = path.relative_to(root).as_posix()
            if name in directories:
                pending.append(name)
            else:
                need(name in files, "PAYLOAD_UNEXPECTED " + name)
                entries[name] = metadata(path, False)
    need(entries.keys() == files.keys() | directories, "PAYLOAD_MISSING")
    return entries


def verify_tree(root, raw, manifest_pin, config_pin):
    root = Path(root)
    need(root.is_absolute() and root.resolve(strict=True) == root, "PAYLOAD_ROOT")
    for folder in (*reversed(root.parents), root):
        metadata(folder, True)
    files, directories = manifest_rows(raw, manifest_pin, config_pin)
    before = inventory(root, files, directories)
    config_bytes = None
    for name, (size, pin) in files.items():
        path = root / name
        need(before[name][4] == size, "PAYLOAD_SIZE " + name)
        with path.open("rb") as stream:
            if name == "service/service-config.json":
                config_bytes = stream.read()
                observed = sha256(config_bytes).hexdigest()
            else:
                observed = file_digest(stream, "sha256").hexdigest()
        need(observed == pin, "PAYLOAD_HASH " + name)
    need(config_bytes is not None and sha256(config_bytes).hexdigest() == config_pin, "PAYLOAD_CONFIG_PIN")
    config = decode(config_bytes)
    need(config == {
        "schema": "BKL046_MARS_PJSR_WINDOWS_SERVICE_V1",
        "serviceSid": SID,
        "python": str(CONTROL / "runtime/python/python.exe"),
        "pythonSha256": files["runtime/python/python.exe"][1],
        "workloadSha256": files["service/workload.py"][1],
        "workerPolicySha256": files["worker-config.json"][1],
    }, "PAYLOAD_CONFIG_BINDING")
    need(inventory(root, files, directories) == before, "PAYLOAD_CHANGED_DURING_READ")
    return {"filesVerified": len(files), "manifestSha256": manifest_pin, "configurationSha256": config_pin,
            "payloadIdentity": ":".join(map(str, before[""][:3]))}


ADMINS = "S-1-5-32-544"
SYSTEM = "S-1-5-18"
USERS = "S-1-5-32-545"
OUTPUT = "bootstrap-output"


def verify_acl(view, directory, output):
    flags = 3 if directory else 0
    expected = [(ADMINS, flags, 0x1f01ff), (SYSTEM, flags, 0x1f01ff),
                (SID, flags, 0x1301bf if output else 0x1200a9)]
    if not output:
        expected.append((USERS, flags, 0x1200a9))
    need(view["owner"] == ADMINS and view["protected"] is True
         and sorted(view["entries"]) == sorted(expected), "PAYLOAD_INSTALL_ACL")


def verify_installation(root, raw, manifest_pin, config_pin, describe):
    """Call from the protected transition with a handle-based descriptor reader."""
    root = Path(root)
    files, directories = manifest_rows(raw, manifest_pin, config_pin)
    before = inventory(root, files, directories)
    result = verify_tree(root, raw, manifest_pin, config_pin)
    need(":".join(map(str, before[""][:3])) == result["payloadIdentity"], "PAYLOAD_INSTALL_ROOT_DRIFT")
    for name in sorted(before):
        is_dir = name in directories
        verify_acl(describe(root / name, is_dir), is_dir, name == OUTPUT)
    need(inventory(root, files, directories) == before, "PAYLOAD_INSTALL_DRIFT")
    result["securityDescriptorsVerified"] = len(before)
    return result

