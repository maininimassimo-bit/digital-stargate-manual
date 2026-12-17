"""Stage the inactive DECam SCM R5 package under its own NTFS policy."""

from contextlib import ExitStack
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path, PurePosixPath
import re
import runpy
import socket
import subprocess
import sys
from uuid import uuid4
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
BASE = Path("C:/ProgramData/DSG-DECam-V4")
PACKAGE = ROOT.parent / "BKL046-MARS-DECam-Pacchetto-SCM-V4-R5-20261210"
PACKAGE_PIN = "3498133e1d0ad24400a291f99f973a661381364bb60cf5c39331784f31073d39"
DELIVERY = ROOT.parent / "BKL046-MARS-DECam-Consegna-SCM-R5-20261210/consegna-protetta.py"
DELIVERY_PIN = "cbf9870a25cfa963a68ea6e6721e76cb71dd26cb16cd12dcefb3946155d08f06"
SCM = ROOT.parent / "BKL046-MARS-DECam-Legame-SCM-V4-20261210/scm.py"
SCM_PIN = "4efac1c8bd4a7bfafab11f372f9d50a8204306828ca423dcbd25c5008a1b3fc0"
OPERATOR = "S-1-5-80-726993227-3746257700-2751424190-944329698-1838485362"
PRINCIPAL = re.compile(r"S-1-(?:5-21-(?:[0-9]+-){3}[0-9]+|5-32-544|5-80-(?:[0-9]+-){4}[0-9]+)")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, pin):
    raw = path.read_bytes()
    need(digest(raw) == pin, "DECAM_SCM_INSTALL_DEPENDENCY")
    return raw


class SecurityAttributes(ct.Structure):
    _fields_ = [("length", w.DWORD), ("descriptor", ct.c_void_p), ("inherit_handle", w.BOOL)]


def create_protected(path, owner, reader):
    need(PRINCIPAL.fullmatch(owner) and PRINCIPAL.fullmatch(reader) and owner != reader,
         "DECAM_SCM_INSTALL_PRINCIPAL")
    sddl = f"O:{owner}D:P(A;OICI;FA;;;SY)(A;OICI;FA;;;{owner})(A;OICI;0x1200a9;;;{reader})"
    security = ct.WinDLL("advapi32", use_last_error=True)
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    pointer = ct.c_void_p()
    convert = security.ConvertStringSecurityDescriptorToSecurityDescriptorW
    convert.argtypes = [w.LPCWSTR,w.DWORD,ct.POINTER(ct.c_void_p),ct.POINTER(w.ULONG)]
    convert.restype = w.BOOL
    create = kernel.CreateDirectoryW
    create.argtypes = [w.LPCWSTR,ct.POINTER(SecurityAttributes)]
    create.restype = w.BOOL
    free = kernel.LocalFree
    free.argtypes = [ct.c_void_p]
    free.restype = ct.c_void_p
    if not convert(sddl, 1, ct.byref(pointer), None):
        raise ct.WinError(ct.get_last_error())
    try:
        attrs = SecurityAttributes(ct.sizeof(SecurityAttributes), pointer, False)
        if not create(str(path), ct.byref(attrs)):
            raise ct.WinError(ct.get_last_error())
    finally:
        free(pointer)


def material():
    frozen = read(PACKAGE/"manifest-installazione.json", PACKAGE_PIN)
    installation = json.loads(frozen)
    files = {row["file"]: read(PACKAGE/row["file"], row["sha256"]) for row in installation["files"]}
    runtime = json.loads(files["manifest-runtime.json"])
    rows = {row["runtimePath"]: row for row in runtime["files"]}
    staged = {Path(key): raw for key, raw in files.items()}
    staged[Path("manifest-installazione.json")] = frozen
    with ZipFile(BytesIO(files["runtime.zip"])) as archive:
        need(len(rows) == 41 and sorted(archive.namelist()) == sorted(["manifest.json",*rows]),
             "DECAM_SCM_INSTALL_ARCHIVE_MEMBERS")
        need(archive.read("manifest.json") == files["manifest-runtime.json"], "DECAM_SCM_INSTALL_ARCHIVE_MANIFEST")
        staged[Path("runtime", "manifest.json")] = files["manifest-runtime.json"]
        for name, row in rows.items():
            relative = PurePosixPath(name)
            need(not relative.is_absolute() and len(relative.parts) == 2 and
                 all(part not in (".","..") and ":" not in part and "\\" not in part for part in relative.parts),
                 "DECAM_SCM_INSTALL_ARCHIVE_PATH")
            data = archive.read(name)
            need(len(data) == row["size"] and digest(data) == row["sha256"], "DECAM_SCM_INSTALL_ARCHIVE_PIN")
            staged[Path("runtime", *relative.parts)] = data
    return staged, runtime


def install(target, files, *, make_root, check_stage, verify_parent, verify_commissioning):
    need(not os.path.lexists(target), "DECAM_SCM_INSTALL_ALREADY_EXISTS")
    pending = target.parent / (".operativo-r5-"+uuid4().hex)
    verify_parent()
    verify_commissioning()
    make_root(pending)
    leaves, directories = [], []
    try:
        for relative, raw in sorted(files.items()):
            need(not relative.is_absolute() and ".." not in relative.parts, "DECAM_SCM_INSTALL_PATH")
            path = pending / relative
            for parent in reversed(path.parents):
                if pending in parent.parents and not parent.exists():
                    parent.mkdir()
                    directories.append(parent)
            with path.open("xb") as out:
                leaves.append(path)
                out.write(raw)
                out.flush()
                os.fsync(out.fileno())
            need(path.read_bytes() == raw, "DECAM_SCM_INSTALL_STAGING_READBACK")
        check_stage(pending)
        verify_parent()
        verify_commissioning()
        pending.rename(target)
    except Exception:
        if pending.is_dir():
            for leaf in reversed(leaves):
                leaf.unlink(missing_ok=True)
            for directory in reversed(directories):
                directory.rmdir()
            pending.rmdir()
        raise
    verify_parent()
    check_stage(target)
    verify_commissioning()


def commissioning(scm, handle):
    seen = scm["snapshot"](handle)
    need(seen["name"] == scm["NAME"] and seen["account"].casefold() == scm["ACCOUNT"].casefold()
         and all(seen[key] == expected for key, expected in {
             "configuredType":16, "runtimeType":16, "startMode":3, "sidType":3,
             "state":1, "pid":0, "serviceError":0, "imagePathSha256":scm["COMMISSIONING"],
         }.items()), "DECAM_SCM_INSTALL_COMMISSIONING_DRIFT")
    return seen


def main(gh):
    need(os.name == "nt" and socket.gethostname().casefold() == "dsg-shared"
         and ct.windll.shell32.IsUserAnAdmin(), "DECAM_SCM_INSTALL_ADMIN_CONTEXT")
    read(DELIVERY, DELIVERY_PIN)
    shipment = runpy.run_path(str(DELIVERY))
    python = shipment["PYTHON"]
    need(Path(sys.executable) == python, "DECAM_SCM_INSTALL_RUNTIME")
    read(python, shipment["PYTHON_PIN"])
    read(gh, shipment["GH_PIN"])
    read(shipment["ATTEST"], shipment["ATTEST_PIN"])
    read(ROOT.parent / "BKL046-MARS-DECam-Identita-V4-20261210/verifica.cjs", "e907f9f751b3afd90854234105fbd119e87f3124f78b16d17c61cd711015bfd7")
    environment = {key: value for key, value in os.environ.items()
                   if not key.upper().startswith("NODE_") and key.upper() != "GH_HOST"}
    environment["GH_HOST"] = "github.com"
    observation = subprocess.run([python, "-I", "-S", "-B", shipment["ATTEST"], gh],
                                 capture_output=True, timeout=35, env=environment)
    need(observation.returncode == 0 and json.loads(observation.stdout)["status"] == "ATTESTED",
         "DECAM_SCM_INSTALL_ATTESTATION")
    files, runtime = material()
    read(SCM, SCM_PIN)
    scm = runpy.run_path(str(SCM))
    control = runpy.run_path(str(PACKAGE/"controllo.py"))
    access = runpy.run_path(str(PACKAGE/"accesso.py"))
    target = BASE / "operativo-r5"

    with ExitStack() as stack:
        _, fence = stack.enter_context(shipment["retained"](BASE))
        service = stack.enter_context(scm["opened"]())
        before = commissioning(scm, service)

        def read_service():
            need(commissioning(scm, service) == before, "DECAM_SCM_INSTALL_SERVICE_CHANGED")

        def check_stage(path):
            with shipment["retained"](path) as (handle, check_path):
                shipment["check_acl"](access, handle)
                need(control["load_manifest"](path/"runtime") == runtime and
                     all((path/name).read_bytes() == raw for name, raw in files.items()),
                     "DECAM_SCM_INSTALL_VERIFICATION")
                check_path()

        install(target, files, make_root=lambda path:create_protected(path,"S-1-5-32-544",OPERATOR),
                check_stage=check_stage, verify_parent=fence, verify_commissioning=read_service)
    print(json.dumps({"installedFiles": len(files), "installManifestSha256": PACKAGE_PIN,
                      "serviceConfigurationChanged": False, "serviceStarted": False,
                      "admissionRequested": False}, sort_keys=True))


if __name__ == "__main__":
    need(len(sys.argv) == 2, "DECAM_SCM_INSTALL_ARGUMENTS")
    main(Path(sys.argv[1]))
