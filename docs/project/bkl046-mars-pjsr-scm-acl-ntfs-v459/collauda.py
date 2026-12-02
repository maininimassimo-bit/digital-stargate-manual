import ctypes as ct
from ctypes import wintypes as w
import csv
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile


HERE = Path(__file__).parent
BASE = HERE.parent
ARCHIVE = Path("U:/coordinatore-r4-bkl046/BKL046-MARS-PJSR-SCM-pacchetto-v427.zip")
ARCHIVE_PIN = "3af573d7dd414c1d60cf143bec4c857b0403ebf46c91b662973f018153f6fb6c"
MANIFEST_PIN = "7e28d2fed009599482975ab031e349808d56e24ec0783eea32a44fdfc1f2fb3b"
security = ct.WinDLL("advapi32", use_last_error=True)
kernel = ct.WinDLL("kernel32", use_last_error=True)
security.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [w.LPCWSTR, w.DWORD, ct.POINTER(ct.c_void_p), ct.POINTER(w.ULONG)]
security.ConvertStringSecurityDescriptorToSecurityDescriptorW.restype = w.BOOL
security.SetFileSecurityW.argtypes = [w.LPCWSTR, w.DWORD, ct.c_void_p]
security.SetFileSecurityW.restype = w.BOOL
kernel.LocalFree.argtypes = [ct.c_void_p]
kernel.LocalFree.restype = ct.c_void_p


def acl(path, owner, system, users, service, *, output=False, deny=False, broaden=False, inherited=False):
    inherit = "OICI" if path.is_dir() else ""
    rows = [(owner, "0x1f01ff"), (system, "0x1f01ff"), (service, "0x1301bf" if output or broaden else "0x1200a9")]
    if not output:
        rows.append((users, "0x1200a9"))
    dacl = "D:" if inherited else "D:P"
    if deny:
        dacl += f"(D;;0x2;;;{service})"
    dacl += "".join(f"(A;{inherit};{mask};;;{sid})" for sid, mask in rows)
    ptr = ct.c_void_p()
    if not security.ConvertStringSecurityDescriptorToSecurityDescriptorW(dacl, 1, ct.byref(ptr), None):
        raise ct.WinError(ct.get_last_error())
    try:
        mode = 4 | (0x20000000 if inherited else 0x80000000)
        if not security.SetFileSecurityW(str(path), mode, ptr):
            raise ct.WinError(ct.get_last_error())
    finally:
        kernel.LocalFree(ptr)


def reject(call, reason):
    try:
        call()
    except ValueError as exc:
        assert str(exc) == reason, (reason, str(exc))
    else:
        raise AssertionError(reason)


def open_outside(handles, path):
    with handles["hold"](path, False, 0x40000000, 7):
        pass


def main(destination):
    module = HERE / "acl_installazione.py"
    source = module.read_bytes()
    adapter = {"__file__": str(module)}
    exec(compile(source, str(module), "exec"), adapter)
    component = adapter["component"]
    pins = adapter["DEPENDENCIES"]
    paths = {
        "albero_installato": "BKL046-MARS-PJSR-SCM-output-v431/albero_installato.py",
        "custodia_r4": "BKL046-MARS-PJSR-SCM-custodia-R4-v458/custodia_r4.py",
        "acl_bootstrap": "BKL046-MARS-PJSR-SCM-bootstrap-v415/workload.py",
        "r4_access": "BKL046-MARS-PJSR-commissioning-v375/payload/service/r4_access.py",
    }
    deps = {name: component(BASE / path, pins[name]) for name, path in paths.items()}
    installation, handles = (deps[key] for key in ("albero_installato", "custodia_r4"))
    descriptor = deps["acl_bootstrap"]["descriptor"]
    sid_text = deps["r4_access"]["sid_text"]
    raw_identity = subprocess.check_output([r"C:\Windows\System32\whoami.exe", "/user", "/fo", "csv", "/nh"], text=True)
    identity, = list(csv.reader(raw_identity.strip().splitlines()))
    owner = identity[1]
    admin = installation["ADMINS"]
    assert owner != admin and re.fullmatch(r"S-1-(?:[0-9]+-)*[0-9]+", owner)
    args = (owner, installation["SYSTEM"], installation["USERS"], installation["SID"])

    with ARCHIVE.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == ARCHIVE_PIN
    state = handles["STATE"]
    assert sha256((state/"active.json").read_bytes()).hexdigest() == handles["PINS"]["active.json"]
    with tempfile.TemporaryDirectory(prefix="acl-tree-", dir=HERE) as name, zipfile.ZipFile(ARCHIVE) as package:
        root = Path(name).resolve() / "stage"
        root.mkdir()
        raw = package.read("manifest-candidato.json")
        config = installation["decode"](raw)["configurationSha256"]
        files, directories = installation["manifest_rows"](raw, MANIFEST_PIN, config)
        for directory in sorted(directories - {""}, key=lambda item: (item.count("/"), item)):
            (root / directory).mkdir()
        for filename in files:
            (root / filename).write_bytes(package.read("payload/" + filename))
        output = root / installation["OUTPUT"]
        for item in sorted(files.keys() | directories):
            path = root / item
            acl(path, *args, output=path == output)

        payload = root / "runtime/python/python.exe"
        with handles["hold"](payload, False, 0x20001, 1) as (h, _):
            view = descriptor(h, sid_text)
            assert view["owner"] == owner and view["protected"]

        def verify(get_descriptor=descriptor):
            return adapter["verify_under_handles"](root, raw, MANIFEST_PIN, config, installation=installation,
                                                    handles=handles, native_descriptor=get_descriptor, sid_text=sid_text)

        reject(lambda: adapter["verify_production"](root, raw, MANIFEST_PIN, config), "PJSR_NATIVE_ACL_PRODUCTION_SCOPE")
        reject(verify, "PAYLOAD_INSTALL_ACL")
        # Only the fixture owner identity differs from the v431 production policy.
        installation["ADMINS"] = owner
        attempts = []
        def check_writer(handle, output_sid_text):
            if not attempts:
                try:
                    open_outside(handles, payload)
                except OSError as exc:
                    attempts.append(exc.winerror)
                else:
                    attempts.append(0)
            return descriptor(handle, output_sid_text)
        validated = verify(check_writer)
        assert attempts == [32]
        open_outside(handles, payload)
        acl(payload, *args, broaden=True)
        reject(verify, "PAYLOAD_INSTALL_ACL")
        acl(payload, *args, deny=True)
        reject(verify, "PJSR_BOOTSTRAP_ACE")
        acl(payload, *args, inherited=True)
        reject(verify, "PAYLOAD_INSTALL_ACL")
        acl(payload, *args)
        assert validate_without_identity(verify()) == validate_without_identity(validated)
        validated.pop("payloadIdentity")

    assert sha256((state/"active.json").read_bytes()).hexdigest() == handles["PINS"]["active.json"]
    validated.update(schema="BKL046_MARS_NTFS_HANDLE_ACL_FIXTURE_V1",
                     moduleSha256=sha256(source).hexdigest(), archiveSha256=ARCHIVE_PIN,
                     descriptorReadbacks=2*validated["securityDescriptorsVerified"],
                     realNtfsDescriptors=True, realProductionOwnerTested=False,
                     productionPolicyRejectedFixtureOwner=True, fixtureOwnerSubstitutedForPositiveTest=True,
                     serviceWriteGrantRejected=True, inheritedAclRejected=True,
                     unexpectedDenyAceRejected=True, writerSharingViolation=32,
                     writerOpenedAfterVerification=True, canonicalRegistryWritten=False,
                     scmChanged=False, pixInsightStarted=False)
    with Path(destination).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(validated, out, sort_keys=True, indent=2)
        out.write("\n")


def validate_without_identity(report):
    return {key: value for key, value in report.items() if key != "payloadIdentity"}


if __name__ == "__main__":
    main(sys.argv[1])

