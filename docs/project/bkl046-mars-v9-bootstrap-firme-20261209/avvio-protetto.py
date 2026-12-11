"""Enter the protected SCM dispatcher from the exact reviewed ImagePath."""
from base64 import b64decode
from hashlib import file_digest, sha256
import os
from pathlib import Path
import re
import stat
import sys


HERE = Path(__file__).parent
ROOT = Path("C:/Program Files/DSG-MARS-v13-OperatorSigner/orientation")
RUNTIME = Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
PIN = re.compile(r"[a-f0-9]{64}")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def read_loader(root, expected):
    path = root / "carica_scm.py"
    before = path.lstat()
    need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
         and not before.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
         "ZTF_BOOT_LOADER_IDENTITY")
    with path.open("rb") as stream:
        raw = stream.read(1024 * 1024 + 1)
        opened = os.fstat(stream.fileno())
    after = path.lstat()
    key = lambda row: (row.st_dev, row.st_ino, row.st_birthtime_ns, row.st_size, row.st_mtime_ns)
    need(key(before) == key(opened) == key(after), "ZTF_BOOT_LOADER_IDENTITY")
    need(0 < len(raw) <= 1024 * 1024 and sha256(raw).hexdigest() == expected, "ZTF_BOOT_LOADER_PIN")
    namespace = {"__name__": "reviewed_orientation_loader", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), namespace)
    return namespace


def verified_dispatch(root, pins, dispatch):
    loader_pin, manifest_pin, plan_pin, trust_pin = pins
    loader = read_loader(root, loader_pin)
    with loader["open_package"](root, manifest_pin, expose_guard=True) as (_, confirm):
        from dispatcher_sonda import parse_service_plan, run_service
        from preflight_autorita import ASSETS, PACKETS, canonical_subject, verify_signed_configuration
        from fonte_r4 import open_record
        from vault_dpapi import NODE, NODE_PIN

        with loader["retained"](root / "plan.json") as (_, stream):
            raw = stream.read(65537)
            need(0 < len(raw) <= 65536 and sha256(raw).hexdigest() == plan_pin, "ZTF_BOOT_PLAN_PIN")
            plan = parse_service_plan(raw)
            config = plan["configuration"]
            fields = {*PACKETS, "trustSha256", "subjectSha256", "installed", "claimDirectory", "claimIdentity"}
            need(set(config) == fields, "ZTF_BOOT_AUTHORITY_FIELDS")
            packets = {name: b64decode(config[name], validate=True) for name in PACKETS}
            need(all(0 < len(raw) <= 24576 for raw in packets.values()), "ZTF_BOOT_AUTHORITY_SIZE")
            need(config["trustSha256"] == trust_pin == sha256(packets["trustRaw"]).hexdigest(),
                 "ZTF_BOOT_TRUST_PIN")
            installed = config["installed"]
            subject = packets["subjectRaw"]
            need(type(installed) is dict and set(installed) == set(ASSETS)
                 and installed["launcherSha256"] == manifest_pin and subject == canonical_subject(installed)
                 and sha256(subject).hexdigest() == config["subjectSha256"], "ZTF_BOOT_SUBJECT_PIN")
            bridge = root / "probe" / "ponte-sonda.cjs"
            with open_record(NODE) as executable, open_record(bridge) as script:
                need(file_digest(executable, "sha256").hexdigest() == NODE_PIN
                     and file_digest(script, "sha256").hexdigest() == plan["bridgeSha256"],
                     "ZTF_BOOT_AUTHORITY_RUNTIME")
                need(verify_signed_configuration(NODE, bridge, config) is True,
                     "ZTF_BOOT_AUTHORITY_VERIFY")
            need(confirm(), "ZTF_BOOT_PACKAGE_DRIFT")
            return dispatch(run_service, plan_pin)


def main(argv):
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
         and Path(sys.executable) == RUNTIME and len(argv) == 4 and all(PIN.fullmatch(pin) for pin in argv),
         "ZTF_BOOT_ARGUMENTS")
    need(HERE == ROOT and ROOT.resolve(strict=True) == ROOT, "ZTF_BOOT_ROOT")
    for name in ("NODE_OPTIONS", "NODE_PATH"):
        os.environ.pop(name, None)
    return verified_dispatch(ROOT, argv, lambda service, plan_pin: service(plan_pin))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
