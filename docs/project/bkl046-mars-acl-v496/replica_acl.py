"""Stage pinned bootstrap bytes and exercise native ACLs only on a new NTFS fixture."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
from pathlib import Path
import tempfile
from zipfile import ZipFile

HERE = Path(__file__).parent
INPUT = HERE / "input"
MANIFEST = "a3659e695a40304d42abf1246fcb987a72ef0ed472e4040e2d905a5b4381c136"
CONFIG = "1c0352cd2fe2d500d7c7be06f90852a7bfaa61b4598b92aaf06cddbeb08c62bd"
BASE = "3af573d7dd414c1d60cf143bec4c857b0403ebf46c91b662973f018153f6fb6c"
V465 = "BKL046-MARS-PJSR-SCM-pacchetto-osservato-v465.zip"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def get_module(archive, member, pin):
    with ZipFile(INPUT / archive) as source:
        raw = source.read(member)
    need(digest(raw) == pin, "ACL_FIXTURE_COMPONENT")
    ns = {"__file__": str(HERE / Path(member).name), "__name__": "pjsr_fixture_component"}
    exec(compile(raw, member, "exec"), ns)
    return ns


def set_acl(path, directory, output, policy, *, extra=False):
    """Apply the exact protected owner/DACL from the v431 policy."""
    security, kernel = (ct.WinDLL(name, use_last_error=True) for name in ("advapi32", "kernel32"))
    convert = security.ConvertStringSecurityDescriptorToSecurityDescriptorW
    convert.argtypes = [w.LPCWSTR, w.DWORD, ct.POINTER(ct.c_void_p), ct.POINTER(w.ULONG)]
    convert.restype = w.BOOL
    apply = security.SetFileSecurityW
    apply.argtypes = [w.LPCWSTR, w.DWORD, ct.c_void_p]
    apply.restype = w.BOOL
    free = kernel.LocalFree
    free.argtypes = [ct.c_void_p]
    free.restype = ct.c_void_p
    inherit = "OICI" if directory else ""
    rows = [(policy["ADMINS"], 0x1f01ff), (policy["SYSTEM"], 0x1f01ff),
            (policy["SID"], 0x1301bf if output or extra else 0x1200a9)]
    if not output:
        rows.append((policy["USERS"], 0x1200a9))
    sddl = "O:" + policy["ADMINS"] + "D:P" + "".join(
        f"(A;{inherit};0x{access:x};;;{sid})" for sid, access in rows)
    ptr = ct.c_void_p()
    if not convert(sddl, 1, ct.byref(ptr), None):
        raise ct.WinError(ct.get_last_error())
    try:
        # OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION | PROTECTED_DACL_SECURITY_INFORMATION
        if not apply(str(path), 0x80000005, ptr):
            raise ct.WinError(ct.get_last_error())
    finally:
        free(ptr)


def populate(root, files, directories, package, policy):
    for name in sorted(directories - {""}, key=lambda item: (item.count("/"), item)):
        (root / name).mkdir()
    overrides = {"worker-config.json": "worker-config.json", "service/service-config.json": "service-config.json"}
    for name, (size, pin) in files.items():
        raw = ((INPUT / overrides[name]).read_bytes() if name in overrides else package.read("payload/" + name))
        need(len(raw) == size and digest(raw) == pin, "ACL_FIXTURE_PAYLOAD")
        with (root / name).open("xb") as file:
            file.write(raw)
    for name in sorted(files.keys() | directories, key=lambda item: (item.count("/"), item), reverse=True):
        set_acl(root / name, name in directories, name == policy["OUTPUT"], policy)


def main():
    need(ct.WinDLL("shell32").IsUserAnAdmin(), "ACL_FIXTURE_ADMIN")
    native = get_module("BKL046-MARS-PJSR-SCM-acl-NTFS-v459.zip", "acl_installazione.py",
                        "0a6602876aa188ee1ca87d305df7240a91c98342f5b1972d9240051418d993a8")
    tree = get_module("BKL046-MARS-PJSR-SCM-output-v431.zip", "albero_installato.py",
                      native["DEPENDENCIES"]["albero_installato"])
    deps = {name: get_module(V465, f"payload/{name}.py", native["DEPENDENCIES"][name])
            for name in ("custodia_r4", "acl_bootstrap", "r4_access")}
    archive = INPUT / "BKL046-MARS-PJSR-SCM-pacchetto-v427.zip"
    need(digest(archive.read_bytes()) == BASE, "ACL_FIXTURE_BASE")
    manifest = (INPUT / "manifest-candidato.json").read_bytes()
    files, directories = tree["manifest_rows"](manifest, MANIFEST, CONFIG)
    with tempfile.TemporaryDirectory(prefix="mars-acl-replica-", dir=HERE) as name, ZipFile(archive) as source:
        root = Path(name).resolve(strict=True) / "stage"
        root.mkdir()
        populate(root, files, directories, source, tree)
        def verify():
            return native["verify_under_handles"](
                root, manifest, MANIFEST, CONFIG, installation=tree, handles=deps["custodia_r4"],
                native_descriptor=deps["acl_bootstrap"]["descriptor"], sid_text=deps["r4_access"]["sid_text"])
        checked = verify()
        need(checked["securityDescriptorsVerified"] == 866, "ACL_FIXTURE_COUNT")
        test_file = root / "runtime/python/python.exe"
        set_acl(test_file, False, False, tree, extra=True)
        try:
            verify()
        except ValueError as exc:
            need(str(exc) == "PAYLOAD_INSTALL_ACL", "ACL_FIXTURE_WRONG_ERROR")
        else:
            raise ValueError("ACL_FIXTURE_BROADENING_ACCEPTED")
        set_acl(test_file, False, False, tree)
        need(verify() == checked, "ACL_FIXTURE_RESTORE")
    return {**checked, "scope":"NTFS_TEMPORARY_FIXTURE", "administratorOwnerMatched": True,
            "broadenedRuntimeAclRejected": True, "scmChanged": False, "pixInsightStarted": False,
            "productionTreeCreated": False}


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))